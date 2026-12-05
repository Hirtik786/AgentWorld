"""
Slack Adapter for AgentWorld.
Mimics Slack Web API: channels, DMs, threads, and history.
Reads and writes ONLY the world DB and emits Slack domain events.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from .base import BaseAdapter, AdapterError
from ..world.models import SlackChannel, SlackMessage


class SlackAdapter(BaseAdapter):
    """Fake Slack API connected to the unified world DB."""

    def list_channels(self) -> List[Dict[str, Any]]:
        """List all public and private channels visible in the workspace."""
        channels = self.session.query(SlackChannel).all()
        return [
            {
                "id": c.id,
                "name": c.name,
                "is_private": c.is_private,
                "topic": c.topic or "",
            }
            for c in channels
        ]

    def _get_or_create_channel(self, channel_identifier: str) -> SlackChannel:
        """Find channel by ID or name; create if not found."""
        channel = (
            self.session.query(SlackChannel)
            .filter((SlackChannel.id == channel_identifier) | (SlackChannel.name == channel_identifier.lstrip("#")))
            .first()
        )
        if not channel:
            channel = SlackChannel(
                id=f"C_{channel_identifier.lstrip('#').upper()}",
                name=channel_identifier.lstrip("#").lower(),
                is_private=False,
                topic=f"Channel for {channel_identifier}",
            )
            self.session.add(channel)
            self.session.flush()
        return channel

    def post_message(
        self,
        channel: str,
        text: str,
        sender: str = "agent",
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Post a message to a channel or thread."""
        if not text or not text.strip():
            raise AdapterError("Message text cannot be empty", code="invalid_text", status_code=400)

        chan = self._get_or_create_channel(channel)
        sim_time = self.get_sim_time()
        msg_id = f"msg_{uuid.uuid4().hex[:10]}"

        msg = SlackMessage(
            id=msg_id,
            channel_id=chan.id,
            sender=sender,
            thread_id=thread_id,
            text=text,
            sent_at_sim=sim_time,
        )
        self.session.add(msg)
        self.session.flush()

        result = {
            "ok": True,
            "channel": chan.name,
            "channel_id": chan.id,
            "ts": str(sim_time),
            "message": {
                "id": msg.id,
                "sender": sender,
                "text": text,
                "thread_id": thread_id,
                "sent_at_sim": sim_time,
            },
        }

        self.emit_event(
            "slack_message_posted",
            {
                "message_id": msg.id,
                "channel": chan.name,
                "channel_id": chan.id,
                "sender": sender,
                "text": text,
                "thread_id": thread_id,
                "sim_time": sim_time,
            },
        )
        return result

    def send_dm(
        self,
        recipient: str,
        text: str,
        sender: str = "agent",
    ) -> Dict[str, Any]:
        """Send a Direct Message to a specific person or persona."""
        if not text or not text.strip():
            raise AdapterError("DM text cannot be empty", code="invalid_text", status_code=400)

        # Represent DMs in a dedicated dm channel
        dm_channel_name = f"dm-{sorted([sender, recipient])[0]}-{sorted([sender, recipient])[1]}"
        chan = self._get_or_create_channel(dm_channel_name)
        chan.is_private = True

        sim_time = self.get_sim_time()
        msg_id = f"msg_{uuid.uuid4().hex[:10]}"
        msg = SlackMessage(
            id=msg_id,
            channel_id=chan.id,
            sender=sender,
            recipient=recipient,
            text=text,
            sent_at_sim=sim_time,
        )
        self.session.add(msg)
        self.session.flush()

        result = {
            "ok": True,
            "recipient": recipient,
            "message": {
                "id": msg.id,
                "sender": sender,
                "recipient": recipient,
                "text": text,
                "sent_at_sim": sim_time,
            },
        }

        self.emit_event(
            "slack_dm_sent",
            {
                "message_id": msg.id,
                "recipient": recipient,
                "sender": sender,
                "text": text,
                "sim_time": sim_time,
            },
        )
        return result

    def read_channel(
        self,
        channel: str,
        limit: int = 50,
        thread_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Read recent messages from a channel or thread in ascending order."""
        chan = (
            self.session.query(SlackChannel)
            .filter((SlackChannel.id == channel) | (SlackChannel.name == channel.lstrip("#")))
            .first()
        )
        if not chan:
            return []

        query = self.session.query(SlackMessage).filter(SlackMessage.channel_id == chan.id)
        if thread_id:
            query = query.filter((SlackMessage.id == thread_id) | (SlackMessage.thread_id == thread_id))

        messages = query.order_by(SlackMessage.sent_at_sim.asc()).limit(limit).all()

        return [
            {
                "id": m.id,
                "sender": m.sender,
                "recipient": m.recipient,
                "text": m.text,
                "thread_id": m.thread_id,
                "sent_at_sim": m.sent_at_sim,
            }
            for m in messages
        ]

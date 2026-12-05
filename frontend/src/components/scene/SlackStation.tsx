import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';
import { useSimulationStore } from '../../store/simulationStore';

export const SlackStation: React.FC = () => {
  const groupRef = useRef<THREE.Group>(null);
  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);
  const damage = useSimulationStore((s) => s.stationDamage['slack'] || 0);

  const isActive = activeStation === 'slack';

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (groupRef.current && isActive) {
      groupRef.current.position.y = Math.sin(t * 3) * 0.05;
    }
  });

  const lastMessage = selectedAction?.tool_name.startsWith('slack')
    ? (selectedAction.args?.text || 'Message posted')
    : '#support: active';

  return (
    <group position={[-5.5, 0, -2]} ref={groupRef}>
      {/* Desk Station Base */}
      <mesh position={[0, 0.4, 0]} receiveShadow>
        <boxGeometry args={[2.5, 0.8, 1.8]} />
        <meshStandardMaterial
          color={damage > 0 ? '#ef4444' : '#1e293b'}
          metalness={0.6}
          roughness={0.4}
        />
      </mesh>

      {/* Floating Slack Chat Wall Screen */}
      <mesh position={[0, 1.8, 0]} castShadow>
        <boxGeometry args={[2.4, 1.4, 0.1]} />
        <meshStandardMaterial
          color="#0f172a"
          emissive={isActive ? '#0d9488' : '#0f172a'}
          emissiveIntensity={isActive ? 0.6 : 0.1}
          roughness={0.2}
        />
      </mesh>

      {/* Slack Station Label */}
      <Text
        position={[0, 2.7, 0]}
        fontSize={0.26}
        color={isActive ? '#2dd4bf' : '#94a3b8'}
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        💬 Slack Zone (#support)
      </Text>

      {/* Message Bubble Preview */}
      <mesh position={[0, 1.8, 0.12]}>
        <planeGeometry args={[2.1, 1.1]} />
        <meshBasicMaterial color="#1e293b" />
      </mesh>

      <Text
        position={[0, 1.8, 0.15]}
        fontSize={0.12}
        maxWidth={1.9}
        color="#f8fafc"
        anchorX="center"
        anchorY="middle"
      >
        {lastMessage.slice(0, 80) + (lastMessage.length > 80 ? '...' : '')}
      </Text>

      {/* Status Ring */}
      <mesh position={[0, 0.82, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[0.9, 1.0, 32]} />
        <meshBasicMaterial color={isActive ? '#14b8a6' : '#334155'} />
      </mesh>
    </group>
  );
};

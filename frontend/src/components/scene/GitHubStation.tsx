import React from 'react';
import { Text } from '@react-three/drei';
import { useSimulationStore } from '../../store/simulationStore';

export const GitHubStation: React.FC = () => {
  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);

  const isActive = activeStation === 'github';
  const hasIssue = selectedAction?.tool_name.startsWith('github');

  return (
    <group position={[0, 0, -5.5]}>
      {/* Board Stand / Table */}
      <mesh position={[0, 0.4, 0]}>
        <boxGeometry args={[4.2, 0.8, 1.2]} />
        <meshStandardMaterial color="#1e293b" roughness={0.4} />
      </mesh>

      {/* Kanban Board Panel */}
      <mesh position={[0, 2.0, 0]}>
        <boxGeometry args={[4.2, 2.2, 0.1]} />
        <meshStandardMaterial
          color="#0f172a"
          emissive={isActive ? '#3b82f6' : '#020617'}
          emissiveIntensity={isActive ? 0.3 : 0.05}
          roughness={0.3}
        />
      </mesh>

      {/* GitHub Station Header */}
      <Text
        position={[0, 3.3, 0]}
        fontSize={0.28}
        color={isActive ? '#60a5fa' : '#94a3b8'}
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        🐙 GitHub Issues & PR Board
      </Text>

      {/* Kanban Column Dividers */}
      <mesh position={[-1.3, 1.9, 0.06]}>
        <boxGeometry args={[1.1, 1.8, 0.02]} />
        <meshBasicMaterial color="#1e293b" />
      </mesh>
      <mesh position={[0, 1.9, 0.06]}>
        <boxGeometry args={[1.1, 1.8, 0.02]} />
        <meshBasicMaterial color="#1e293b" />
      </mesh>
      <mesh position={[1.3, 1.9, 0.06]}>
        <boxGeometry args={[1.1, 1.8, 0.02]} />
        <meshBasicMaterial color="#1e293b" />
      </mesh>

      {/* Column Labels */}
      <Text position={[-1.3, 2.65, 0.08]} fontSize={0.11} color="#94a3b8" anchorX="center">
        To Do
      </Text>
      <Text position={[0, 2.65, 0.08]} fontSize={0.11} color="#94a3b8" anchorX="center">
        In Progress
      </Text>
      <Text position={[1.3, 2.65, 0.08]} fontSize={0.11} color="#22c55e" anchorX="center">
        Closed / PRs
      </Text>

      {/* Active Issue Card */}
      {hasIssue && (
        <group position={[0, 1.9, 0.12]}>
          <mesh>
            <boxGeometry args={[1.0, 0.6, 0.04]} />
            <meshStandardMaterial color="#2563eb" emissive="#1d4ed8" emissiveIntensity={0.6} />
          </mesh>
          <Text
            position={[0, 0, 0.03]}
            fontSize={0.09}
            maxWidth={0.9}
            color="#ffffff"
            anchorX="center"
            anchorY="middle"
          >
            {selectedAction?.args?.title ? selectedAction.args.title.slice(0, 35) + '...' : '#42 Dispatch Bug'}
          </Text>
        </group>
      )}
    </group>
  );
};

import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';
import { useSimulationStore } from '../../store/simulationStore';

export const ManagerOffice: React.FC = () => {
  const planeRef = useRef<THREE.Group>(null);
  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);

  const isEscalation = selectedAction?.tool_name === 'slack.post_message' && selectedAction.args?.channel === 'manager';

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (planeRef.current && isEscalation) {
      // Paper plane bobbing motion
      planeRef.current.position.y = 1.4 + Math.sin(t * 4) * 0.15;
      planeRef.current.rotation.y = t * 1.5;
    }
  });

  return (
    <group position={[5.5, 0, 4.5]}>
      {/* Executive Desk */}
      <mesh position={[0, 0.45, 0]}>
        <boxGeometry args={[2.2, 0.9, 1.4]} />
        <meshStandardMaterial color="#451a03" roughness={0.3} />
      </mesh>

      {/* Glass Wall Enclosure */}
      <mesh position={[0, 1.5, -0.7]}>
        <boxGeometry args={[2.8, 2.4, 0.05]} />
        <meshPhysicalMaterial
          color="#94a3b8"
          transmission={0.8}
          transparent
          opacity={0.6}
          roughness={0.1}
        />
      </mesh>
      <mesh position={[-1.4, 1.5, 0]}>
        <boxGeometry args={[0.05, 2.4, 1.4]} />
        <meshPhysicalMaterial
          color="#94a3b8"
          transmission={0.8}
          transparent
          opacity={0.6}
          roughness={0.1}
        />
      </mesh>

      {/* Glowing Paper Plane (Escalation Token) */}
      {isEscalation && (
        <group ref={planeRef} position={[0, 1.4, 0]}>
          <mesh rotation={[Math.PI / 4, 0, 0]}>
            <coneGeometry args={[0.25, 0.6, 3]} />
            <meshStandardMaterial color="#fef08a" emissive="#eab308" emissiveIntensity={1.5} />
          </mesh>
          <Text position={[0, 0.4, 0]} fontSize={0.13} color="#facc15" anchorX="center">
            ✈️ Escalation Approval
          </Text>
        </group>
      )}

      {/* Manager Station Header */}
      <Text
        position={[0, 2.9, 0]}
        fontSize={0.24}
        color={isEscalation ? '#facc15' : '#94a3b8'}
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        👔 Manager Office: Ali Raza
      </Text>
      <Text position={[0, 2.5, 0]} fontSize={0.13} color="#cbd5e1" anchorX="center">
        Policy: Strictly NO Discounts
      </Text>
    </group>
  );
};

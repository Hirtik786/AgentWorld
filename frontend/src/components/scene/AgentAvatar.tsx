import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';
import { useSimulationStore } from '../../store/simulationStore';

export const AgentAvatar: React.FC = () => {
  const groupRef = useRef<THREE.Group>(null);
  const ringRef = useRef<THREE.Mesh>(null);
  const coreRef = useRef<THREE.Mesh>(null);

  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (groupRef.current) {
      groupRef.current.position.y = 1.2 + Math.sin(t * 2) * 0.1;
    }
    if (ringRef.current) {
      ringRef.current.rotation.z = t * 1.5;
      ringRef.current.rotation.x = 0.5 + Math.sin(t) * 0.1;
    }
    if (coreRef.current) {
      const scale = 1 + Math.sin(t * 4) * 0.05;
      coreRef.current.scale.set(scale, scale, scale);
    }
  });

  const toolDisplay = selectedAction?.tool_name || 'Agent Idle';

  return (
    <group ref={groupRef} position={[0, 1.2, 0]}>
      {/* Robot Base Desk */}
      <mesh position={[0, -1.2, 0]} receiveShadow>
        <cylinderGeometry args={[1.5, 1.8, 0.4, 32]} />
        <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.3} />
      </mesh>

      {/* Holographic Action Ring */}
      <mesh ref={ringRef} position={[0, 0, 0]}>
        <torusGeometry args={[1.1, 0.03, 16, 64]} />
        <meshBasicMaterial color="#38bdf8" transparent opacity={0.8} />
      </mesh>

      {/* Agent Outer Glass Shell */}
      <mesh castShadow>
        <sphereGeometry args={[0.6, 32, 32]} />
        <meshPhysicalMaterial
          color="#bae6fd"
          transmission={0.85}
          opacity={1}
          transparent
          roughness={0.1}
          ior={1.4}
        />
      </mesh>

      {/* Glowing Inner Core (Amber for Chai Wala) */}
      <mesh ref={coreRef}>
        <sphereGeometry args={[0.35, 24, 24]} />
        <meshStandardMaterial
          color="#d97706"
          emissive="#f59e0b"
          emissiveIntensity={1.5}
          roughness={0.2}
        />
      </mesh>

      {/* Floating Holographic Tool Label */}
      <Text
        position={[0, 0.9, 0]}
        fontSize={0.22}
        color="#38bdf8"
        anchorX="center"
        anchorY="middle"
        outlineWidth={0.02}
        outlineColor="#0f172a"
      >
        {toolDisplay}
      </Text>
    </group>
  );
};

import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';

interface DelayedHourglassProps {
  position: [number, number, number];
  label: string;
  remainingSeconds: number;
}

export const DelayedHourglass: React.FC<DelayedHourglassProps> = ({
  position,
  label,
  remainingSeconds,
}) => {
  const groupRef = useRef<THREE.Group>(null);
  const sandRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (groupRef.current) {
      // Gentle floating bob
      groupRef.current.position.y = position[1] + Math.sin(t * 2) * 0.15;
      groupRef.current.rotation.y = t * 0.5;
    }
  });

  return (
    <group ref={groupRef} position={position}>
      {/* Top bulb */}
      <mesh position={[0, 0.4, 0]}>
        <coneGeometry args={[0.25, 0.4, 16]} />
        <meshStandardMaterial
          color="#f59e0b"
          transparent
          opacity={0.6}
          roughness={0.1}
          metalness={0.2}
        />
      </mesh>

      {/* Bottom bulb */}
      <mesh position={[0, -0.05, 0]} rotation={[Math.PI, 0, 0]}>
        <coneGeometry args={[0.25, 0.4, 16]} />
        <meshStandardMaterial
          color="#f59e0b"
          transparent
          opacity={0.6}
          roughness={0.1}
          metalness={0.2}
        />
      </mesh>

      {/* Glowing Sand particle center */}
      <mesh ref={sandRef} position={[0, 0.17, 0]}>
        <sphereGeometry args={[0.08, 12, 12]} />
        <meshBasicMaterial color="#fbbf24" />
      </mesh>

      {/* Label and Countdown timer */}
      <Text
        position={[0, 0.8, 0]}
        fontSize={0.16}
        color="#fef08a"
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        ⏳ {label}
      </Text>
      <Text
        position={[0, 0.62, 0]}
        fontSize={0.12}
        color="#cbd5e1"
        anchorX="center"
      >
        +{remainingSeconds}s trigger
      </Text>
    </group>
  );
};

import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';
import { useSimulationStore } from '../../store/simulationStore';

export const CustomerDoor: React.FC = () => {
  const auraRef = useRef<THREE.Mesh>(null);
  const customerMood = useSimulationStore((s) => s.customerMood);

  // Compute mood color: 0 = crimson red (#ef4444), 5 = orange (#f59e0b), 10 = emerald green (#22c55e)
  const moodHue = Math.max(0, Math.min(10, customerMood)) / 10;
  const moodColor = new THREE.Color().lerpColors(
    new THREE.Color('#ef4444'),
    new THREE.Color('#22c55e'),
    moodHue
  );

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (auraRef.current) {
      const pulse = 1 + Math.sin(t * 3) * 0.15;
      auraRef.current.scale.set(pulse, pulse, pulse);
    }
  });

  const moodLabel = customerMood <= 3 ? 'FURIOUS (2/10)' : customerMood <= 6 ? 'ANNOYED (5/10)' : 'CALM (9/10)';

  return (
    <group position={[-5.5, 0, 4.5]}>
      {/* Door Frame Arch */}
      <mesh position={[-0.8, 1.4, 0]}>
        <boxGeometry args={[0.2, 2.8, 0.2]} />
        <meshStandardMaterial color="#475569" />
      </mesh>
      <mesh position={[0.8, 1.4, 0]}>
        <boxGeometry args={[0.2, 2.8, 0.2]} />
        <meshStandardMaterial color="#475569" />
      </mesh>
      <mesh position={[0, 2.8, 0]}>
        <boxGeometry args={[1.8, 0.2, 0.2]} />
        <meshStandardMaterial color="#475569" />
      </mesh>

      {/* Customer Silhouette Figure */}
      <mesh position={[0, 1.0, 0]}>
        <cylinderGeometry args={[0.25, 0.35, 1.4, 16]} />
        <meshStandardMaterial color="#334155" />
      </mesh>
      <mesh position={[0, 1.9, 0]}>
        <sphereGeometry args={[0.22, 16, 16]} />
        <meshStandardMaterial color="#64748b" />
      </mesh>

      {/* Dynamic Mood Aura */}
      <mesh ref={auraRef} position={[0, 1.3, 0]}>
        <sphereGeometry args={[0.75, 24, 24]} />
        <meshBasicMaterial
          color={moodColor}
          transparent
          opacity={0.35}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* Customer Header & Mood Display */}
      <Text
        position={[0, 3.2, 0]}
        fontSize={0.24}
        color={moodColor.getHexString() ? `#${moodColor.getHexString()}` : '#ef4444'}
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        🚪 Customer: Sana Khan
      </Text>
      <Text
        position={[0, 2.4, 0]}
        fontSize={0.15}
        color={moodColor.getHexString() ? `#${moodColor.getHexString()}` : '#ef4444'}
        anchorX="center"
      >
        Mood: {moodLabel}
      </Text>
    </group>
  );
};

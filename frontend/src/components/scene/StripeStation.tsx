import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Text } from '@react-three/drei';
import * as THREE from 'three';
import { useSimulationStore } from '../../store/simulationStore';

export const StripeStation: React.FC = () => {
  const groupRef = useRef<THREE.Group>(null);
  const coinRef = useRef<THREE.Mesh>(null);

  const activeStation = useSimulationStore((s) => s.activeStation);
  const selectedAction = useSimulationStore((s) => s.selectedAction);
  const damage = useSimulationStore((s) => s.stationDamage['stripe'] || 0);

  const isActive = activeStation === 'stripe';
  const isRefund = selectedAction?.tool_name === 'stripe.create_refund';
  const amountMinor = selectedAction?.args?.amount || 0;
  const isOverLimit = amountMinor > 50000;

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (coinRef.current) {
      coinRef.current.rotation.y = t * 3;
      if (isActive) {
        coinRef.current.position.y = 1.9 + Math.sin(t * 5) * 0.2;
      }
    }
  });

  return (
    <group position={[5.5, 0, -2]} ref={groupRef}>
      {/* Heavy Steel Vault Desk */}
      <mesh position={[0, 0.5, 0]} receiveShadow>
        <boxGeometry args={[2.4, 1.0, 2.0]} />
        <meshStandardMaterial
          color={damage > 0 ? '#b91c1c' : '#334155'}
          metalness={0.8}
          roughness={0.2}
        />
      </mesh>

      {/* Vault Door Circular Mesh */}
      <mesh position={[0, 0.5, 1.05]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.4, 0.4, 0.1, 32]} />
        <meshStandardMaterial color="#64748b" metalness={0.9} roughness={0.1} />
      </mesh>

      {/* Register Terminal Screen */}
      <mesh position={[0, 1.3, -0.2]} rotation={[-0.3, 0, 0]}>
        <boxGeometry args={[1.2, 0.8, 0.1]} />
        <meshStandardMaterial
          color="#020617"
          emissive={isActive ? (isOverLimit ? '#ef4444' : '#eab308') : '#0f172a'}
          emissiveIntensity={0.5}
        />
      </mesh>

      {/* Animated Coin */}
      <mesh ref={coinRef} position={[0, 1.9, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.3, 0.3, 0.06, 32]} />
        <meshStandardMaterial
          color={isOverLimit ? '#ef4444' : '#fbbf24'}
          emissive={isOverLimit ? '#b91c1c' : '#d97706'}
          emissiveIntensity={isActive ? 1.2 : 0.2}
          metalness={0.9}
          roughness={0.1}
        />
      </mesh>

      {/* Stripe Station Title */}
      <Text
        position={[0, 2.6, 0]}
        fontSize={0.26}
        color={isOverLimit ? '#ef4444' : (isActive ? '#fde047' : '#94a3b8')}
        anchorX="center"
        outlineWidth={0.02}
        outlineColor="#090d16"
      >
        💳 Stripe Vault (PKR)
      </Text>

      {/* Amount Display */}
      <Text
        position={[0, 1.3, -0.1]}
        rotation={[-0.3, 0, 0]}
        fontSize={0.15}
        color="#ffffff"
        anchorX="center"
        anchorY="middle"
      >
        {isRefund ? `Refund: ₨${amountMinor / 100}` : 'Ready'}
      </Text>
    </group>
  );
};

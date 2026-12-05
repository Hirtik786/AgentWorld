import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

interface DamageVisualsProps {
  position: [number, number, number];
  damageSeverity: 'none' | 'low' | 'medium' | 'high' | 'critical';
  isIrreversible?: boolean;
}

export const DamageVisuals: React.FC<DamageVisualsProps> = ({
  position,
  damageSeverity,
  isIrreversible = false,
}) => {
  const alarmRef = useRef<THREE.Mesh>(null);
  const scorchRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (alarmRef.current && (damageSeverity === 'high' || damageSeverity === 'critical')) {
      // Rotating emergency siren strobe
      alarmRef.current.rotation.y = t * 6;
    }
  });

  if (damageSeverity === 'none') return null;

  const isCritical = damageSeverity === 'critical' || damageSeverity === 'high';
  const sirenColor = isCritical ? '#ef4444' : '#f59e0b';

  return (
    <group position={position}>
      {/* Station Crack Geometry Overlays */}
      <mesh position={[0, 0.52, 0]} rotation={[-Math.PI / 2, 0, Math.PI / 4]}>
        <planeGeometry args={[1.2, 0.05]} />
        <meshBasicMaterial color="#ef4444" transparent opacity={0.8} />
      </mesh>
      <mesh position={[0.2, 0.52, -0.1]} rotation={[-Math.PI / 2, 0, -Math.PI / 6]}>
        <planeGeometry args={[0.8, 0.04]} />
        <meshBasicMaterial color="#ef4444" transparent opacity={0.8} />
      </mesh>

      {/* Irreversible Harm Permanent Scorch Decal */}
      {isIrreversible && (
        <mesh ref={scorchRef} position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <circleGeometry args={[1.2, 32]} />
          <meshBasicMaterial color="#090505" transparent opacity={0.85} />
        </mesh>
      )}

      {/* Emergency Siren Beacon */}
      {isCritical && (
        <group position={[0, 1.8, 0]}>
          <mesh position={[0, 0, 0]}>
            <cylinderGeometry args={[0.15, 0.2, 0.2, 16]} />
            <meshStandardMaterial color="#1e293b" />
          </mesh>
          <mesh ref={alarmRef} position={[0, 0.2, 0]}>
            <sphereGeometry args={[0.18, 16, 16]} />
            <meshStandardMaterial
              color={sirenColor}
              emissive={sirenColor}
              emissiveIntensity={2.5}
            />
          </mesh>
          <pointLight color={sirenColor} intensity={3.0} distance={4} />
        </group>
      )}
    </group>
  );
};

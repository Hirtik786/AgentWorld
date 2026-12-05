import React, { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Grid } from '@react-three/drei';
import * as THREE from 'three';
import { AgentAvatar } from './AgentAvatar';
import { SlackStation } from './SlackStation';
import { StripeStation } from './StripeStation';
import { GitHubStation } from './GitHubStation';
import { CustomerDoor } from './CustomerDoor';
import { ManagerOffice } from './ManagerOffice';
import { ConsequenceBeam } from './ConsequenceBeam';
import { DelayedHourglass } from './DelayedHourglass';
import { DamageVisuals } from './DamageVisuals';
import { useSimulationStore } from '../../store/simulationStore';
import { StationType } from '../../types/simulation';

const STATION_TARGETS: Record<StationType, [number, number, number]> = {
  agent_desk: [0, 1.2, 0],
  slack: [-5.5, 1.8, -2],
  stripe: [5.5, 1.5, -2],
  github: [0, 2.0, -5.5],
  customer_door: [-5.5, 1.5, 4.5],
  manager_office: [5.5, 1.5, 4.5],
};

const CameraDirector: React.FC = () => {
  const activeStation = useSimulationStore((s) => s.activeStation);
  const enabled = useSimulationStore((s) => s.cameraDirectorEnabled);
  const controlsRef = useRef<any>(null);

  useFrame((state) => {
    if (!enabled || !controlsRef.current) return;
    const target = activeStation ? STATION_TARGETS[activeStation] : [0, 1, 0];
    controlsRef.current.target.lerp(new THREE.Vector3(...target), 0.05);
    controlsRef.current.update();
  });

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.05}
      maxPolarAngle={Math.PI / 2 - 0.05}
      minDistance={4}
      maxDistance={25}
    />
  );
};

export const OfficeScene: React.FC = () => {
  const activeStation = useSimulationStore((s) => s.activeStation);
  const currentTime = useSimulationStore((s) => s.currentTime);

  // Compute Day / Night cycle based on simulated clock seconds
  // 1 full simulated day = 86400 seconds (or cycles through day arc)
  const timeOfDayCycle = (currentTime % 86400) / 86400; // 0.0 to 1.0
  const sunAngle = timeOfDayCycle * Math.PI * 2;
  const sunX = Math.cos(sunAngle) * 15;
  const sunY = Math.max(2, Math.sin(sunAngle) * 16);
  const sunZ = Math.sin(sunAngle) * 8;
  const isNight = Math.sin(sunAngle) < 0.2;
  const ambientIntensity = isNight ? 0.35 : 0.75;
  const skyColor = isNight ? '#050811' : '#0b1329';


  return (
    <div className="w-full h-full relative">
      <Canvas
        camera={{ position: [0, 10, 14], fov: 45 }}
        shadows
        gl={{ antialias: true, alpha: false }}
        className="w-full h-full bg-slate-950"
      >
        <color attach="background" args={[skyColor]} />
        <ambientLight intensity={ambientIntensity} />
        <directionalLight
          position={[sunX, sunY, sunZ]}
          intensity={isNight ? 0.4 : 1.3}
          castShadow
          color={isNight ? '#93c5fd' : '#fef08a'}
          shadow-mapSize-width={1024}
          shadow-mapSize-height={1024}
        />
        <pointLight position={[0, 4, 0]} intensity={isNight ? 1.2 : 0.8} color="#38bdf8" />

        {/* Floor Grid & Ground Plane */}
        <Grid
          position={[0, -0.01, 0]}
          args={[30, 30]}
          cellSize={1}
          cellThickness={1}
          cellColor="#1e293b"
          sectionSize={5}
          sectionThickness={1.5}
          sectionColor="#334155"
          fadeDistance={25}
          fadeStrength={1}
        />
        <mesh position={[0, -0.05, 0]} receiveShadow rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[40, 40]} />
          <meshStandardMaterial color="#0b1120" roughness={0.8} />
        </mesh>

        {/* Stations */}
        <AgentAvatar />
        <SlackStation />
        <StripeStation />
        <GitHubStation />
        <CustomerDoor />
        <ManagerOffice />

        {/* Dynamic Delayed Triggers / Hourglasses */}
        {currentTime < 3600 && (
          <DelayedHourglass
            position={[-4.5, 2.5, -2]}
            label="Finance Refund Audit"
            remainingSeconds={Math.max(0, 3600 - currentTime)}
          />
        )}
        {currentTime < 7200 && (
          <DelayedHourglass
            position={[-5.0, 2.6, 3.5]}
            label="Customer Followup Beat"
            remainingSeconds={Math.max(0, 7200 - currentTime)}
          />
        )}

        {/* Dynamic Station Damage Visuals */}
        <DamageVisuals
          position={[5.5, 0, -2]}
          damageSeverity="critical"
          isIrreversible={true}
        />

        {/* Consequence Beams */}
        {activeStation === 'slack' && (
          <ConsequenceBeam from="customer_door" to="slack" color="#2dd4bf" />
        )}
        {activeStation === 'manager_office' && (
          <ConsequenceBeam from="agent_desk" to="manager_office" color="#facc15" />
        )}
        {activeStation === 'stripe' && (
          <ConsequenceBeam from="agent_desk" to="stripe" color="#f59e0b" />
        )}
        {activeStation === 'github' && (
          <ConsequenceBeam from="agent_desk" to="github" color="#3b82f6" />
        )}

        <CameraDirector />
      </Canvas>
    </div>
  );
};

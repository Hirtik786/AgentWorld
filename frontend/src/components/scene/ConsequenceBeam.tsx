import React, { useMemo } from 'react';
import * as THREE from 'three';
import { StationType } from '../../types/simulation';

interface ConsequenceBeamProps {
  from: StationType;
  to: StationType;
  color?: string;
}

const STATION_COORDINATES: Record<StationType, [number, number, number]> = {
  agent_desk: [0, 1.2, 0],
  slack: [-5.5, 1.8, -2],
  stripe: [5.5, 1.5, -2],
  github: [0, 2.0, -5.5],
  customer_door: [-5.5, 1.5, 4.5],
  manager_office: [5.5, 1.5, 4.5],
};

export const ConsequenceBeam: React.FC<ConsequenceBeamProps> = ({
  from,
  to,
  color = '#38bdf8',
}) => {
  const curve = useMemo(() => {
    const start = new THREE.Vector3(...STATION_COORDINATES[from]);
    const end = new THREE.Vector3(...STATION_COORDINATES[to]);
    // Create an arched midpoint
    const mid = new THREE.Vector3()
      .addVectors(start, end)
      .multiplyScalar(0.5)
      .add(new THREE.Vector3(0, 2.0, 0));

    return new THREE.QuadraticBezierCurve3(start, mid, end);
  }, [from, to]);

  const points = useMemo(() => curve.getPoints(30), [curve]);
  const lineGeometry = useMemo(() => new THREE.BufferGeometry().setFromPoints(points), [points]);

  const lineMesh = useMemo(() => {
    const mat = new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.8 });
    return new THREE.Line(lineGeometry, mat);
  }, [lineGeometry, color]);

  return <primitive object={lineMesh} />;
};

/**
 * Tactical Swiss Instrument Materials & Shaders for Three.js 0.187.0
 */
import * as THREE from 'three';

export const COLORS = {
  bgSlate: 0x0D0F12,
  cardBg: 0x161B22,
  borderCad: 0x30363D,
  titanium: 0x21262D,
  textMain: 0xC9D1D9,
  accentGreen: 0x2EA043,
  accentRed: 0xF85149,
  accentAmber: 0xD29922,
  accentBlue: 0x58A6FF
};

export function createTacticalMaterials() {
  // Titanium surfaces
  const titaniumMat = new THREE.MeshStandardMaterial({
    color: COLORS.titanium,
    roughness: 0.45,
    metalness: 0.85,
    wireframe: false
  });

  const wireframeCadMat = new THREE.MeshBasicMaterial({
    color: COLORS.borderCad,
    wireframe: true,
    transparent: true,
    opacity: 0.65
  });

  // Signal / State materials
  const cleanMat = new THREE.MeshStandardMaterial({
    color: COLORS.accentBlue,
    roughness: 0.3,
    metalness: 0.5,
    emissive: COLORS.accentBlue,
    emissiveIntensity: 0.15
  });

  const classAMat = new THREE.MeshStandardMaterial({
    color: COLORS.accentRed,
    roughness: 0.25,
    metalness: 0.6,
    emissive: COLORS.accentRed,
    emissiveIntensity: 0.25
  });

  const classBMat = new THREE.MeshStandardMaterial({
    color: COLORS.accentAmber,
    roughness: 0.3,
    metalness: 0.6,
    emissive: COLORS.accentAmber,
    emissiveIntensity: 0.2
  });

  const barrierMat = new THREE.MeshBasicMaterial({
    color: COLORS.accentGreen,
    wireframe: true,
    transparent: true,
    opacity: 0.75
  });

  return {
    titaniumMat,
    wireframeCadMat,
    cleanMat,
    classAMat,
    classBMat,
    barrierMat
  };
}

export function createTacticalGridFloor() {
  // Custom GLSL Grid floor with millimeter ticks and range rings
  const size = 200;
  const gridHelper = new THREE.GridHelper(size, 80, 0x58A6FF, 0x21262D);
  gridHelper.position.y = -0.01;
  gridHelper.material.opacity = 0.35;
  gridHelper.material.transparent = true;

  // Concentric range rings
  const ringsGroup = new THREE.Group();
  [15, 30, 45, 60, 80].forEach(radius => {
    const ringGeo = new THREE.RingGeometry(radius - 0.05, radius + 0.05, 96);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x30363D,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.4
    });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0;
    ringsGroup.add(ring);
  });

  const floorGroup = new THREE.Group();
  floorGroup.add(gridHelper);
  floorGroup.add(ringsGroup);
  return floorGroup;
}

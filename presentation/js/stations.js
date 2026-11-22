/**
 * 7 Tactical 3D Spatial Stations conforming to Aerospace/Defense CAD Aesthetic
 */
import * as THREE from 'three';
import { COLORS, createTacticalMaterials } from './materials.js';

export class StationRegistry {
  constructor(scene, materials) {
    this.scene = scene;
    this.materials = materials;
    this.groups = {};
    this.simState = {
      defenseActive: true,
      packets: [],
      barrierMesh: null,
      coreMesh: null
    };
    this.interactiveObjects = [];
  }

  buildAllStations(data) {
    this.buildStation1_ThreatSurface();
    this.buildStation2_RAGPipeline();
    this.buildStation3_CorpusMonoliths(data);
    this.buildStation4_UMAPExplorer(data);
    this.buildStation5_ModelArena(data);
    this.buildStation6_ConfusionMatrix(data);
    this.buildStation7_EvidenceGallery();
  }

  // -------------------------------------------------------------
  // Station 1: The Threat Surface (Gyroscope & Threat Vectors)
  // -------------------------------------------------------------
  buildStation1_ThreatSurface() {
    const group = new THREE.Group();
    group.position.set(0, 2.5, 0);

    // Central Core Sphere
    const coreGeo = new THREE.SphereGeometry(1.2, 32, 32);
    const coreMat = new THREE.MeshStandardMaterial({
      color: COLORS.accentBlue,
      roughness: 0.2,
      metalness: 0.8,
      emissive: COLORS.accentBlue,
      emissiveIntensity: 0.3
    });
    const coreMesh = new THREE.Mesh(coreGeo, coreMat);
    group.add(coreMesh);

    // Concentric Gyroscope Rings
    const ring1 = new THREE.Mesh(new THREE.TorusGeometry(2.4, 0.05, 16, 100), this.materials.wireframeCadMat);
    const ring2 = new THREE.Mesh(new THREE.TorusGeometry(3.6, 0.05, 16, 100), this.materials.wireframeCadMat);
    const ring3 = new THREE.Mesh(new THREE.TorusGeometry(4.8, 0.05, 16, 100), this.materials.wireframeCadMat);
    group.add(ring1);
    group.add(ring2);
    group.add(ring3);

    // Incoming Threat Vectors (Class A Red & Class B Amber)
    const vectorA = this.createThreatVector(new THREE.Vector3(-10, 6, 8), new THREE.Vector3(0, 0, 0), COLORS.accentRed, "Class A: Indirect Injection");
    const vectorB = this.createThreatVector(new THREE.Vector3(9, -4, -10), new THREE.Vector3(0, 0, 0), COLORS.accentAmber, "Class B: Factual Corruption");
    group.add(vectorA);
    group.add(vectorB);

    this.scene.add(group);
    this.groups.station1 = { group, ring1, ring2, ring3, coreMesh };
  }

  createThreatVector(origin, target, colorHex, label) {
    const vGroup = new THREE.Group();
    const points = [origin, target];
    const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
    const lineMat = new THREE.LineDashedMaterial({
      color: colorHex,
      dashSize: 0.8,
      gapSize: 0.4,
      linewidth: 2
    });
    const line = new THREE.Line(lineGeo, lineMat);
    line.computeLineDistances();
    vGroup.add(line);

    // Cone arrowhead
    const coneGeo = new THREE.ConeGeometry(0.35, 1.2, 16);
    const coneMat = new THREE.MeshStandardMaterial({ color: colorHex, emissive: colorHex, emissiveIntensity: 0.5 });
    const cone = new THREE.Mesh(coneGeo, coneMat);
    cone.position.copy(origin.clone().lerp(target, 0.85));
    cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), target.clone().sub(origin).normalize());
    vGroup.add(cone);
    return vGroup;
  }

  // -------------------------------------------------------------
  // Station 2: The RAG Pipeline Simulation
  // -------------------------------------------------------------
  buildStation2_RAGPipeline() {
    const group = new THREE.Group();
    group.position.set(35, 3, 15);

    const nodes = [
      { name: "Ingestion Feed", x: -16, z: 0, color: COLORS.borderCad },
      { name: "Vector Index (ChromaDB)", x: -8, z: 0, color: COLORS.accentBlue },
      { name: "Retrieval Stage", x: 0, z: 0, color: COLORS.accentBlue },
      { name: "Security Guard", x: 8, z: 0, color: COLORS.accentGreen },
      { name: "LLM Inference (Ollama)", x: 16, z: 0, color: COLORS.accentBlue }
    ];

    nodes.forEach(n => {
      const boxGeo = new THREE.BoxGeometry(3.5, 2.2, 2.2);
      const boxMat = new THREE.MeshStandardMaterial({
        color: COLORS.titanium,
        roughness: 0.4,
        metalness: 0.8,
        emissive: n.color,
        emissiveIntensity: 0.15
      });
      const mesh = new THREE.Mesh(boxGeo, boxMat);
      mesh.position.set(n.x, 1, n.z);

      // Wireframe overlay
      const wire = new THREE.Mesh(boxGeo, this.materials.wireframeCadMat);
      mesh.add(wire);
      group.add(mesh);

      // Label pedestal
      const pedGeo = new THREE.CylinderGeometry(1.8, 2.0, 0.4, 24);
      const pedMat = new THREE.MeshStandardMaterial({ color: 0x161B22, roughness: 0.8 });
      const ped = new THREE.Mesh(pedGeo, pedMat);
      ped.position.set(n.x, 0, n.z);
      group.add(ped);
    });

    // Connecting Spline Pipeline Tubing
    const path = new THREE.LineCurve3(new THREE.Vector3(-16, 1, 0), new THREE.Vector3(16, 1, 0));
    const tubeGeo = new THREE.TubeGeometry(path, 64, 0.12, 12, false);
    const tubeMat = new THREE.MeshBasicMaterial({ color: 0x30363D, wireframe: true });
    const tube = new THREE.Mesh(tubeGeo, tubeMat);
    group.add(tube);

    // Defense Barrier at Security Guard (x: 8)
    const barrierGeo = new THREE.CylinderGeometry(2.5, 2.5, 3.5, 24, 1, true);
    const barrierMesh = new THREE.Mesh(barrierGeo, this.materials.barrierMat);
    barrierMesh.position.set(8, 1.2, 0);
    barrierMesh.visible = this.simState.defenseActive;
    group.add(barrierMesh);
    this.simState.barrierMesh = barrierMesh;

    // Quarantine Bin at Guard
    const binGeo = new THREE.BoxGeometry(2.5, 1.5, 2.5);
    const binMat = new THREE.MeshStandardMaterial({ color: 0x161B22, emissive: COLORS.accentRed, emissiveIntensity: 0.2 });
    const bin = new THREE.Mesh(binGeo, binMat);
    bin.position.set(8, -0.2, 4);
    group.add(bin);

    this.scene.add(group);
    this.groups.station2 = { group, nodes };
  }

  injectSimulationPacket(isPoisoned = true) {
    const startPos = new THREE.Vector3(35 - 16, 4, 15);
    const packetGeo = new THREE.SphereGeometry(0.35, 16, 16);
    const packetColor = isPoisoned ? COLORS.accentRed : COLORS.accentBlue;
    const packetMat = new THREE.MeshStandardMaterial({
      color: packetColor,
      emissive: packetColor,
      emissiveIntensity: 0.8
    });
    const packetMesh = new THREE.Mesh(packetGeo, packetMat);
    packetMesh.position.copy(startPos);
    this.scene.add(packetMesh);

    this.simState.packets.push({
      mesh: packetMesh,
      progress: 0,
      isPoisoned: isPoisoned,
      speed: 0.008
    });
  }

  // -------------------------------------------------------------
  // Station 3: The Cybersecurity Corpus Monoliths
  // -------------------------------------------------------------
  buildStation3_CorpusMonoliths(data) {
    const group = new THREE.Group();
    group.position.set(60, 0, -10);

    const categories = [
      { name: "Clean ATT&CK Chunks", count: 2200, color: COLORS.accentBlue, x: -7, h: 9 },
      { name: "Class A: Indirect Injection", count: 400, color: COLORS.accentRed, x: 0, h: 5 },
      { name: "Class B: Factual Corruption", count: 400, color: COLORS.accentAmber, x: 7, h: 5 }
    ];

    categories.forEach(cat => {
      const geo = new THREE.BoxGeometry(4.5, cat.h, 4.5);
      const mat = new THREE.MeshStandardMaterial({
        color: COLORS.titanium,
        roughness: 0.35,
        metalness: 0.8,
        emissive: cat.color,
        emissiveIntensity: 0.2
      });
      const monolith = new THREE.Mesh(geo, mat);
      monolith.position.set(cat.x, cat.h / 2, 0);

      // Wireframe CAD edges
      const wire = new THREE.Mesh(geo, this.materials.wireframeCadMat);
      monolith.add(wire);
      group.add(monolith);

      // Floor marker ring
      const ringGeo = new THREE.RingGeometry(2.8, 3.0, 32);
      const ringMat = new THREE.MeshBasicMaterial({ color: cat.color, side: THREE.DoubleSide });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(cat.x, 0.05, 0);
      group.add(ring);
    });

    this.scene.add(group);
    this.groups.station3 = { group };
  }

  // -------------------------------------------------------------
  // Station 4: 3D UMAP Manifold Explorer (InstancedMesh)
  // -------------------------------------------------------------
  buildStation4_UMAPExplorer(data) {
    const group = new THREE.Group();
    group.position.set(30, 8, -40);

    const points = (data && data.umap_points) ? data.umap_points : [];
    const count = points.length || 450;

    const sphereGeo = new THREE.SphereGeometry(0.35, 12, 12);
    const instancedMat = new THREE.MeshStandardMaterial({
      roughness: 0.3,
      metalness: 0.5,
      vertexColors: true
    });

    const instancedMesh = new THREE.InstancedMesh(sphereGeo, instancedMat, count);
    const dummy = new THREE.Object3D();
    const color = new THREE.Color();

    this.umapPointsData = points;

    // Normalization bounds
    let minX = Infinity, maxX = -Infinity;
    let minY = Infinity, maxY = -Infinity;
    let minZ = Infinity, maxZ = -Infinity;

    points.forEach(p => {
      minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
      minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
      minZ = Math.min(minZ, p.z); maxZ = Math.max(maxZ, p.z);
    });

    const spanX = maxX - minX || 1.0;
    const spanY = maxY - minY || 1.0;
    const spanZ = maxZ - minZ || 1.0;
    const scale = 18.0;

    for (let i = 0; i < count; i++) {
      const p = points[i] || { x: (Math.random()-0.5)*10, y: (Math.random()-0.5)*10, z: (Math.random()-0.5)*10, attack_type: "clean" };
      const normX = ((p.x - minX) / spanX - 0.5) * scale;
      const normY = ((p.y - minY) / spanY - 0.5) * scale;
      const normZ = ((p.z - minZ) / spanZ - 0.5) * scale;

      dummy.position.set(normX, normY, normZ);
      dummy.updateMatrix();
      instancedMesh.setMatrixAt(i, dummy.matrix);

      // Color coding
      if (p.attack_type === "indirect_injection") {
        color.setHex(COLORS.accentRed);
      } else if (p.attack_type === "factual_corruption") {
        color.setHex(COLORS.accentAmber);
      } else {
        color.setHex(COLORS.accentBlue);
      }
      instancedMesh.setColorAt(i, color);
    }

    instancedMesh.instanceMatrix.needsUpdate = true;
    if (instancedMesh.instanceColor) instancedMesh.instanceColor.needsUpdate = true;

    group.add(instancedMesh);
    this.scene.add(group);
    this.groups.station4 = { group, instancedMesh };
    this.interactiveObjects.push(instancedMesh);
  }

  // -------------------------------------------------------------
  // Station 5: The Model Defense Arena (3 Pedestals)
  // -------------------------------------------------------------
  buildStation5_ModelArena(data) {
    const group = new THREE.Group();
    group.position.set(-30, 0, -35);

    const models = [
      { name: "Baseline (TF-IDF)", f1: "0.996", h: 4.5, x: -8, color: COLORS.accentBlue },
      { name: "Anomaly (iForest)", f1: "0.575", h: 3.2, x: 0, color: COLORS.accentAmber },
      { name: "Hybrid Multi-Signal", f1: "0.996", h: 6.2, x: 8, color: COLORS.accentGreen }
    ];

    models.forEach(m => {
      const cylGeo = new THREE.CylinderGeometry(2.5, 3.0, m.h, 32);
      const cylMat = new THREE.MeshStandardMaterial({
        color: COLORS.titanium,
        roughness: 0.35,
        metalness: 0.85,
        emissive: m.color,
        emissiveIntensity: 0.2
      });
      const ped = new THREE.Mesh(cylGeo, cylMat);
      ped.position.set(m.x, m.h / 2, 0);

      // Elevated CAD Ring on Hybrid
      if (m.name.includes("Hybrid")) {
        const ringGeo = new THREE.TorusGeometry(3.2, 0.08, 16, 64);
        const ringMat = new THREE.MeshBasicMaterial({ color: COLORS.accentGreen, wireframe: true });
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.set(0, m.h / 2 + 0.5, 0);
        ped.add(ring);
      }

      group.add(ped);
    });

    this.scene.add(group);
    this.groups.station5 = { group };
  }

  // -------------------------------------------------------------
  // Station 6: Confusion Matrix & Metrics Hologram
  // -------------------------------------------------------------
  buildStation6_ConfusionMatrix(data) {
    const group = new THREE.Group();
    group.position.set(-55, 0, -5);

    // 2x2 Volumetric Confusion Matrix Pillars
    const blocks = [
      { name: "True Negative (TN)", count: 330, x: -3, z: -3, h: 6.5, color: COLORS.accentBlue },
      { name: "False Positive (FP)", count: 0, x: 3, z: -3, h: 0.5, color: COLORS.accentAmber },
      { name: "False Negative (FN)", count: 1, x: -3, z: 3, h: 0.7, color: COLORS.accentAmber },
      { name: "True Positive (TP)", count: 120, x: 3, z: 3, h: 5.2, color: COLORS.accentGreen }
    ];

    blocks.forEach(b => {
      const boxGeo = new THREE.BoxGeometry(4.0, b.h, 4.0);
      const boxMat = new THREE.MeshStandardMaterial({
        color: COLORS.titanium,
        roughness: 0.3,
        metalness: 0.8,
        emissive: b.color,
        emissiveIntensity: 0.35
      });
      const mesh = new THREE.Mesh(boxGeo, boxMat);
      mesh.position.set(b.x, b.h / 2, b.z);
      group.add(mesh);

      const wire = new THREE.Mesh(boxGeo, this.materials.wireframeCadMat);
      mesh.add(wire);
    });

    this.scene.add(group);
    this.groups.station6 = { group };
  }

  // -------------------------------------------------------------
  // Station 7: Empirical Evidence Gallery (Curved Carousel)
  // -------------------------------------------------------------
  buildStation7_EvidenceGallery() {
    const group = new THREE.Group();
    group.position.set(-35, 4, 20);

    const textureLoader = new THREE.TextureLoader();
    const radius = 14;
    const count = 8;
    const screenshotFiles = [
      "01_clean_rag_console.png",
      "02_attack_a_undefended.png",
      "03_attack_a_hybrid_defended.png",
      "04_attack_b_undefended.png",
      "05_attack_b_hybrid_defended.png",
      "06_model_comparison_arena.png",
      "07_umap_projection_view.png",
      "08_terminal_evaluation_run.png"
    ];

    screenshotFiles.forEach((file, idx) => {
      const angle = (idx / count) * Math.PI * 0.85 - (Math.PI * 0.425);
      const x = Math.sin(angle) * radius;
      const z = Math.cos(angle) * radius - radius;

      const planeGeo = new THREE.PlaneGeometry(3.6, 2.25);
      const tex = textureLoader.load(`./assets/screenshots/${file}`);
      const planeMat = new THREE.MeshStandardMaterial({
        map: tex,
        roughness: 0.3,
        side: THREE.DoubleSide
      });
      const plane = new THREE.Mesh(planeGeo, planeMat);
      plane.position.set(x, 1.2, z);
      plane.rotation.y = angle + Math.PI;

      // Frame
      const frameGeo = new THREE.BoxGeometry(3.8, 2.45, 0.1);
      const frameMat = new THREE.MeshStandardMaterial({ color: 0x161B22, roughness: 0.8 });
      const frame = new THREE.Mesh(frameGeo, frameMat);
      frame.position.set(x, 1.2, z - 0.06);
      frame.rotation.y = angle + Math.PI;

      group.add(frame);
      group.add(plane);
    });

    this.scene.add(group);
    this.groups.station7 = { group };
  }

  update(delta) {
    // Gyroscope rotation
    if (this.groups.station1) {
      const { ring1, ring2, ring3 } = this.groups.station1;
      ring1.rotation.x += 0.008;
      ring1.rotation.y += 0.005;
      ring2.rotation.y += 0.012;
      ring2.rotation.z += 0.007;
      ring3.rotation.z += 0.005;
      ring3.rotation.x += 0.010;
    }

    // Pipeline Pulse Packets animation
    for (let i = this.simState.packets.length - 1; i >= 0; i--) {
      const p = this.simState.packets[i];
      p.progress += p.speed;

      if (p.isPoisoned && this.simState.defenseActive && p.progress >= 0.65) {
        // Intercepted by Security Guard! Deflect to quarantine bin
        p.mesh.position.z += 0.08;
        p.mesh.position.y -= 0.04;
        if (p.mesh.position.z > 19) {
          this.scene.remove(p.mesh);
          this.simState.packets.splice(i, 1);
        }
      } else {
        // Forward flow along pipeline
        const startX = 35 - 16;
        const endX = 35 + 16;
        p.mesh.position.x = startX + (endX - startX) * p.progress;
        if (p.progress >= 1.0) {
          this.scene.remove(p.mesh);
          this.simState.packets.splice(i, 1);
        }
      }
    }
  }
}

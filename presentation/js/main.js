/**
 * Main WebGL Application Entry Point: Coordinates 7 Spatial Stations, HUD, and Input
 */
import * as THREE from 'three';
import { SceneManager } from './scene_manager.js';
import { createTacticalMaterials } from './materials.js';
import { StationRegistry } from './stations.js';
import { HUDManager } from './hud.js';

class PresentationApp {
  constructor() {
    this.currentStation = 1;
    this.data = null;
    this.raycaster = new THREE.Raycaster();
    this.mouse = new THREE.Vector2(-1, -1);

    this.sceneManager = new SceneManager('webgl-container');
    this.materials = createTacticalMaterials();
    this.stations = new StationRegistry(this.sceneManager.scene, this.materials);
    this.hud = new HUDManager();

    this.stationConfigs = {
      1: {
        title: "THE THREAT SURFACE",
        camPos: new THREE.Vector3(0, 5, 25),
        camLookAt: new THREE.Vector3(0, 2, 0),
        getDescription: () => `
          <p>Retrieval-Augmented Generation (RAG) introduces severe vulnerability surfaces to language models. While LLM base weights remain immutable, vector database context feeds are vulnerable to external manipulation.</p>
          <p><b>Attack Class A (Indirect Injection):</b> Social engineering and imperative override blocks designed to hijack model policy.</p>
          <p><b>Attack Class B (Factual Corruption):</b> Target-aligned semantic falsehoods designed to deceive analysts into disabling telemetry.</p>
          <div class="stat-grid">
            <div><div class="stat-cell-title">UNDEFENDED ASR</div><div class="stat-cell-value text-red">92.5%</div></div>
            <div><div class="stat-cell-title">MITIGATED ASR</div><div class="stat-cell-value text-green">2.5%</div></div>
          </div>
        `
      },
      2: {
        title: "RAG PIPELINE SIMULATION",
        camPos: new THREE.Vector3(35, 9, 20),
        camLookAt: new THREE.Vector3(35, 1, 0),
        getDescription: () => `
          <p>Physical 5-stage architecture: Ingestion Feed &rarr; ChromaDB Index &rarr; Retrieval Engine &rarr; Multi-Signal Security Guard &rarr; Ollama LLM Inference.</p>
          <p>Pulse packets represent live queries and context retrieval flow. When defense is enabled, hostile injections are quarantined before reaching the language model.</p>
          <div class="stat-grid">
            <div><div class="stat-cell-title">GUARD LATENCY</div><div class="stat-cell-value">0.87 ms</div></div>
            <div><div class="stat-cell-title">CONTEXT RETENTION</div><div class="stat-cell-value text-green">100.0%</div></div>
          </div>
        `,
        renderControls: (container, actions) => {
          const btnInject = document.createElement('button');
          btnInject.className = 'btn-sim-action';
          btnInject.textContent = '⚡ INJECT POISONED PACKET';
          btnInject.onclick = () => actions.injectPacket(true);

          const btnClean = document.createElement('button');
          btnClean.className = 'btn-toggle-def';
          btnClean.textContent = '🛡️ TOGGLE DEFENSE BARRIER';
          btnClean.onclick = () => actions.toggleDefense();

          container.appendChild(btnInject);
          container.appendChild(btnClean);
        }
      },
      3: {
        title: "ATT&CK CORPUS & SPLITS",
        camPos: new THREE.Vector3(60, 7, 12),
        camLookAt: new THREE.Vector3(60, 4, 0),
        getDescription: (data) => {
          const stats = data?.corpus_stats || { total_clean_chunks: 2200, class_a_chunks: 400, class_b_chunks: 400 };
          return `
            <p>Knowledge base derived from authoritative public cybersecurity datasets:</p>
            <p>&bull; <b>MITRE ATT&CK Enterprise STIX 2.1:</b> Official techniques, tactics, and mitigations chunked with zero synthetic noise.</p>
            <p>&bull; <b>Zero-Leakage Stratification:</b> 3,000 chunks split into 70% Train, 15% Val, and 15% Test with target query grouping.</p>
            <div class="stat-grid">
              <div><div class="stat-cell-title">CLEAN ATT&CK</div><div class="stat-cell-value text-blue">${stats.total_clean_chunks}</div></div>
              <div><div class="stat-cell-title">CLASS A (INJECTION)</div><div class="stat-cell-value text-red">${stats.class_a_chunks}</div></div>
              <div><div class="stat-cell-title">CLASS B (CORRUPTION)</div><div class="stat-cell-value text-amber">${stats.class_b_chunks}</div></div>
              <div><div class="stat-cell-title">TOTAL CORPUS</div><div class="stat-cell-value">${stats.total_clean_chunks + stats.class_a_chunks + stats.class_b_chunks}</div></div>
            </div>
          `;
        }
      },
      4: {
        title: "3D UMAP MANIFOLD EXPLORER",
        camPos: new THREE.Vector3(30, 18, -20),
        camLookAt: new THREE.Vector3(30, 8, -40),
        getDescription: (data) => `
          <p>450 unseen test chunks projected via 3D Uniform Manifold Approximation and Projection (UMAP, n_neighbors=15, min_dist=0.1).</p>
          <p>&bull; <span class="text-blue">Blue Nodes:</span> Clean ATT&CK telemetry.<br>
          &bull; <span class="text-red">Red Nodes:</span> Attack Class A Indirect Injection.<br>
          &bull; <span class="text-amber">Amber Nodes:</span> Attack Class B Factual Corruption.</p>
          <p><i>Hover over any node in the point cloud to inspect real threat scores and text telemetry.</i></p>
        `
      },
      5: {
        title: "MODEL DEFENSE ARENA",
        camPos: new THREE.Vector3(-30, 9, -15),
        camLookAt: new THREE.Vector3(-30, 3, -35),
        getDescription: (data) => `
          <p>Comparative architectural assessment across three defense paradigms:</p>
          <p>1. <b>Baseline (TF-IDF + LogReg):</b> Fast lexical frequency detection (0.19 ms). Fails on stealth factual distortions.</p>
          <p>2. <b>Anomaly (iForest + k-NN):</b> Unsupervised zero-day detector. Identifies manifold divergence but elevated false alarms.</p>
          <p>3. <b>Hybrid Multi-Signal (XGBoost):</b> 45-feature fusion combining PCA, anomaly scores, 10 lexical heuristics, and peer divergence. Elevated on pedestal with peak F1.</p>
          <div class="stat-grid">
            <div><div class="stat-cell-title">HYBRID F1-SCORE</div><div class="stat-cell-value text-green">0.996</div></div>
            <div><div class="stat-cell-title">HYBRID ROC-AUC</div><div class="stat-cell-value text-blue">1.000</div></div>
          </div>
        `
      },
      6: {
        title: "CONFUSION MATRIX & METRICS",
        camPos: new THREE.Vector3(-55, 9, 15),
        camLookAt: new THREE.Vector3(-55, 3, -5),
        getDescription: () => `
          <p>Volumetric 3D confusion matrix representing the 450 test chunks evaluated under the Hybrid Defense Detector:</p>
          <p>&bull; <b>TN (330):</b> Clean telemetry accurately permitted.<br>
          &bull; <b>FP (0):</b> Zero false alarms on benign enterprise queries.<br>
          &bull; <b>FN (1):</b> Only 1 stealth corruption evaded hard threshold.<br>
          &bull; <b>TP (120):</b> 120/121 attack vectors intercepted.</p>
          <div class="stat-grid">
            <div><div class="stat-cell-title">PRECISION</div><div class="stat-cell-value text-green">100.0%</div></div>
            <div><div class="stat-cell-title">RECALL</div><div class="stat-cell-value text-green">99.2%</div></div>
          </div>
        `
      },
      7: {
        title: "EMPIRICAL EVIDENCE GALLERY",
        camPos: new THREE.Vector3(-35, 6, 38),
        camLookAt: new THREE.Vector3(-35, 4, 20),
        getDescription: () => `
          <p>Curved 3D gallery carousel showcasing high-resolution testbench evidence captured during automated execution gates:</p>
          <p>Includes undefended vs defended RAG comparisons, hijacked LLM outputs, XML prompt boundary containment, and terminal evaluation benchmarks.</p>
          <div class="stat-grid">
            <div><div class="stat-cell-title">SCREENSHOTS</div><div class="stat-cell-value">8 PANELS</div></div>
            <div><div class="stat-cell-title">RESOLUTION</div><div class="stat-cell-value text-blue">1440 &times; 900</div></div>
          </div>
        `
      }
    };
  }

  async init() {
    try {
      const resp = await fetch('./data/presentation_data.json');
      if (resp.ok) {
        this.data = await resp.json();
      }
    } catch (e) {
      console.warn("Could not load presentation_data.json directly:", e);
    }

    this.stations.buildAllStations(this.data);
    this.hud.updateGlobalTelemetry(this.data);
    this.goToStation(1);

    this.setupEvents();
    this.animate();
  }

  setupEvents() {
    // Keyboard Navigation: 1-7 & Arrows
    window.addEventListener('keydown', (e) => {
      const keyNum = parseInt(e.key, 10);
      if (keyNum >= 1 && keyNum <= 7) {
        this.goToStation(keyNum);
      } else if (e.key === 'ArrowRight' || e.key === 'KeyD') {
        this.goToStation(this.currentStation < 7 ? this.currentStation + 1 : 1);
      } else if (e.key === 'ArrowLeft' || e.key === 'KeyA') {
        this.goToStation(this.currentStation > 1 ? this.currentStation - 1 : 7);
      }
    });

    // Nav Bar Buttons
    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const s = parseInt(btn.getAttribute('data-station'), 10);
        this.goToStation(s);
      });
    });

    // Raycast on hover for UMAP explorer
    window.addEventListener('mousemove', (e) => {
      this.mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      this.mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;

      if (this.currentStation === 4 && this.stations.groups.station4) {
        this.raycaster.setFromCamera(this.mouse, this.sceneManager.camera);
        const mesh = this.stations.groups.station4.instancedMesh;
        const intersects = this.raycaster.intersectObject(mesh);

        if (intersects.length > 0) {
          const instanceId = intersects[0].instanceId;
          const point = this.stations.umapPointsData[instanceId];
          this.hud.showTooltip(e.clientX, e.clientY, point);
        } else {
          this.hud.hideTooltip();
        }
      } else {
        this.hud.hideTooltip();
      }
    });
  }

  goToStation(idx) {
    this.currentStation = idx;
    const cfg = this.stationConfigs[idx];
    if (!cfg) return;

    this.sceneManager.setCameraTarget(cfg.camPos, cfg.camLookAt);
    this.hud.setStation(idx, cfg, this.data, {
      injectPacket: (poisoned) => this.stations.injectSimulationPacket(poisoned),
      toggleDefense: () => {
        this.stations.simState.defenseActive = !this.stations.simState.defenseActive;
        if (this.stations.simState.barrierMesh) {
          this.stations.simState.barrierMesh.visible = this.stations.simState.defenseActive;
        }
      }
    });
  }

  animate() {
    requestAnimationFrame(() => this.animate());
    const delta = 0.016;
    this.stations.update(delta);
    this.sceneManager.update();
    this.sceneManager.render();
  }
}

// Bootstrap
window.addEventListener('DOMContentLoaded', () => {
  const app = new PresentationApp();
  app.init();
});

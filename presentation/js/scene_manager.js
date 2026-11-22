/**
 * Three.js Scene, Camera, Lighting & Post-Processing Manager
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { COLORS, createTacticalGridFloor } from './materials.js';

export class SceneManager {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    this.width = window.innerWidth;
    this.height = window.innerHeight;

    // Scene with Tactical Fog
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(COLORS.bgSlate);
    this.scene.fog = new THREE.FogExp2(COLORS.bgSlate, 0.012);

    // Camera
    this.camera = new THREE.PerspectiveCamera(45, this.width / this.height, 0.1, 400);
    this.camera.position.set(0, 5, 25);

    // Damped camera targets
    this.targetPos = new THREE.Vector3(0, 5, 25);
    this.targetLookAt = new THREE.Vector3(0, 2, 0);
    this.currentLookAt = new THREE.Vector3(0, 2, 0);

    // Renderer
    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setSize(this.width, this.height);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.0;
    this.container.appendChild(this.renderer.domElement);

    // Controls
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.05;
    this.controls.maxPolarAngle = Math.PI / 2 - 0.05; // Stay above grid floor
    this.controls.minDistance = 5;
    this.controls.maxDistance = 120;

    // Lighting
    this.setupLighting();

    // Floor
    this.scene.add(createTacticalGridFloor());

    // Post-Processing: Subtle tactical bloom & FXAA
    this.setupPostProcessing();

    // Resize listener
    window.addEventListener('resize', () => this.onResize());
  }

  setupLighting() {
    const ambientLight = new THREE.AmbientLight(0xC9D1D9, 0.7);
    this.scene.add(ambientLight);

    const dirLight1 = new THREE.DirectionalLight(0x58A6FF, 1.2);
    dirLight1.position.set(40, 60, 40);
    this.scene.add(dirLight1);

    const dirLight2 = new THREE.DirectionalLight(0x2EA043, 0.4);
    dirLight2.position.set(-40, 20, -30);
    this.scene.add(dirLight2);

    const coreLight = new THREE.PointLight(0x58A6FF, 1.5, 30);
    coreLight.position.set(0, 4, 0);
    this.scene.add(coreLight);
  }

  setupPostProcessing() {
    this.composer = new EffectComposer(this.renderer);
    const renderPass = new RenderPass(this.scene, this.camera);
    this.composer.addPass(renderPass);

    // Subtle bloom: threshold 0.85, strength 0.35, radius 0.4 (No blinding neon)
    const bloomPass = new UnrealBloomPass(
      new THREE.Vector2(this.width, this.height),
      0.35, // strength
      0.4,  // radius
      0.85  // threshold
    );
    this.composer.addPass(bloomPass);

    const outputPass = new OutputPass();
    this.composer.addPass(outputPass);
  }

  setCameraTarget(pos, lookAt) {
    this.targetPos.copy(pos);
    this.targetLookAt.copy(lookAt);
  }

  onResize() {
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.camera.aspect = this.width / this.height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(this.width, this.height);
    this.composer.setSize(this.width, this.height);
  }

  update() {
    // Smooth camera lerp
    this.camera.position.lerp(this.targetPos, 0.05);
    this.currentLookAt.lerp(this.targetLookAt, 0.05);
    this.controls.target.copy(this.currentLookAt);
    this.controls.update();
  }

  render() {
    this.composer.render();
  }
}

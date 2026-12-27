// First-person walking: click to lock the pointer, WASD to walk, Shift to run, Esc to leave.
// The feet follow the floor below (steps up to `step`), and walls stop the body (`radius`); both are
// ray casts against the scene, accelerated with three-mesh-bvh.
import * as THREE from 'three';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh';

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

const KEYS = { KeyW: 'f', KeyS: 'b', KeyA: 'l', KeyD: 'r', ArrowUp: 'f', ArrowDown: 'b', ArrowLeft: 'l', ArrowRight: 'r' };

export class Walker {
  constructor(camera, dom, colliders, { eye = 1.65, radius = 0.3, speed = 1.5, run = 3.5, step = 0.25 } = {}) {
    Object.assign(this, { camera, colliders, eye, radius, speed, run, step });
    for (const mesh of colliders) mesh.geometry.boundsTree ??= (mesh.geometry.computeBoundsTree(), mesh.geometry.boundsTree);
    this.controls = new PointerLockControls(camera, dom);
    this.held = new Set();
    this.running = false;
    this.feet = null; // floor height under the walker; null until placed
    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
    addEventListener('keydown', (e) => {
      if (KEYS[e.code]) this.held.add(KEYS[e.code]);
      if (e.key === 'Shift') this.running = true;
    });
    addEventListener('keyup', (e) => {
      if (KEYS[e.code]) this.held.delete(KEYS[e.code]);
      if (e.key === 'Shift') this.running = false;
    });
    this.controls.addEventListener('lock', () => this.place());
    this.controls.addEventListener('unlock', () => this.held.clear());
  }

  get active() {
    return this.controls.isLocked;
  }

  cast(origin, dir, far) {
    this.ray.set(origin, dir);
    this.ray.far = far;
    return this.ray.intersectObjects(this.colliders, false)[0] ?? null;
  }

  // Drops the walker onto the floor below the camera.
  place() {
    const p = this.camera.position;
    const hit = this.cast(new THREE.Vector3(p.x, p.y + 0.2, p.z), new THREE.Vector3(0, -1, 0), 50);
    this.feet = hit ? hit.point.y : p.y - this.eye;
    p.y = this.feet + this.eye;
  }

  // Moves by the held keys; `force` lets tests drive it without a pointer lock.
  update(dt, force = false) {
    if (!(this.active || force) || this.feet === null) return;
    const forward = new THREE.Vector3();
    this.camera.getWorldDirection(forward);
    forward.y = 0;
    forward.normalize();
    const right = new THREE.Vector3(-forward.z, 0, forward.x);
    const wish = new THREE.Vector3()
      .addScaledVector(forward, (this.held.has('f') ? 1 : 0) - (this.held.has('b') ? 1 : 0))
      .addScaledVector(right, (this.held.has('r') ? 1 : 0) - (this.held.has('l') ? 1 : 0));
    if (wish.lengthSq() > 0) {
      wish.normalize().multiplyScalar((this.running ? this.run : this.speed) * dt);
      // Each horizontal axis separately, so a wall stops one component and the walker slides along it.
      for (const axis of [new THREE.Vector3(Math.sign(wish.x), 0, 0), new THREE.Vector3(0, 0, Math.sign(wish.z))]) {
        const amount = Math.abs(axis.x ? wish.x : wish.z);
        if (!amount) continue;
        let blocked = false;
        for (const h of [this.step + 0.05, 1.0, this.eye - 0.1]) { // knees, waist, head
          const from = new THREE.Vector3(this.camera.position.x, this.feet + h, this.camera.position.z);
          if (this.cast(from, axis, amount + this.radius)) blocked = true;
        }
        if (!blocked) this.camera.position.addScaledVector(axis, amount);
      }
    }
    // Floor: look down from just above step height; climb small steps, fall down larger drops.
    const p = this.camera.position;
    const hit = this.cast(new THREE.Vector3(p.x, this.feet + this.step, p.z), new THREE.Vector3(0, -1, 0), 30);
    if (hit) {
      const target = hit.point.y;
      this.feet = target > this.feet ? target : Math.max(target, this.feet - 9.8 * dt * 0.6);
    }
    p.y = this.feet + this.eye;
  }
}

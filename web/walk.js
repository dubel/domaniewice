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
  constructor(camera, dom, colliders, { eye = 1.65, radius = 0.3, speed = 1.5, run = 3.5, step = 0.25, sway = 1 } = {}) {
    Object.assign(this, { camera, colliders, eye, radius, speed, run, step, swayAmount: sway });
    // indirect: the packed glb shares index buffers between meshes, and a default BVH build reorders them in place
    for (const mesh of colliders) mesh.geometry.boundsTree ??= (mesh.geometry.computeBoundsTree({ indirect: true }), mesh.geometry.boundsTree);
    this.controls = new PointerLockControls(camera, dom);
    this.held = new Set();
    this.running = false;
    this.feet = null; // floor height under the walker; null until placed
    this.height = null; // smoothed floor height, so steps are climbed, not teleported
    this.phase = 0; // gait: pi per step
    this.sway = 0; // 0 standing .. 1 walking
    this.offset = new THREE.Vector3();
    this.roll = 0;
    this.ground = null; // last floor hit, for the footstep surface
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
    this.unsway();
    const p = this.camera.position;
    const hit = this.cast(new THREE.Vector3(p.x, p.y + 0.2, p.z), new THREE.Vector3(0, -1, 0), 50);
    this.feet = this.height = hit ? hit.point.y : p.y - this.eye;
    this.ground = hit;
    p.y = this.feet + this.eye;
  }

  // Moves by the held keys; `force` lets tests drive it without a pointer lock.
  update(dt, force = false) {
    if (!(this.active || force) || this.feet === null) return;
    this.unsway();
    const before = this.camera.position.clone();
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
    if (hit) this.ground = hit;
    this.height += (this.feet - this.height) * (1 - Math.exp(-dt * 14));
    p.y = this.height + this.eye;

    // Gait: a slight bob and sway in step with the distance walked, fading out when standing.
    const walked = Math.hypot(p.x - before.x, p.z - before.z), moving = walked > 0.2 * this.speed * dt;
    this.phase += (walked / (this.running ? 1.05 : 0.68)) * Math.PI;
    this.sway += ((moving ? 1 : 0) - this.sway) * (1 - Math.exp(-dt * (moving ? 5 : 7)));
    const a = this.sway * this.swayAmount * (this.running ? 1.5 : 1);
    this.offset.copy(right).multiplyScalar(0.0085 * a * Math.sin(this.phase));
    this.offset.y = -0.013 * a * (0.5 + 0.5 * Math.cos(2 * this.phase)); // lowest when the foot lands
    this.roll = 0.0016 * a * Math.sin(this.phase);
    p.add(this.offset);
    this.camera.rotateZ(this.roll);
  }

  // Takes last frame's sway off the camera, so that it never accumulates in position or mouse look.
  unsway() {
    this.camera.position.sub(this.offset);
    this.camera.rotateZ(-this.roll);
    this.offset.set(0, 0, 0);
    this.roll = 0;
  }
}

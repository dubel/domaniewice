// GPU time of a frame with EXT_disjoint_timer_query_webgl2 (results arrive a few frames late), averaged
// over half a second. Reports null where the extension is missing (some browsers, headless Chrome).
export class GpuTimer {
  constructor(gl) {
    this.gl = gl;
    this.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    this.pending = [];
    this.sum = 0;
    this.count = 0;
    this.lastReport = performance.now();
    this.ms = null;
  }

  begin() {
    if (!this.ext) return;
    const q = this.gl.createQuery();
    this.gl.beginQuery(this.ext.TIME_ELAPSED_EXT, q);
    this.pending.push(q);
  }

  end() {
    if (!this.ext) return;
    const gl = this.gl;
    gl.endQuery(this.ext.TIME_ELAPSED_EXT);
    const disjoint = gl.getParameter(this.ext.GPU_DISJOINT_EXT);
    while (this.pending.length && gl.getQueryParameter(this.pending[0], gl.QUERY_RESULT_AVAILABLE)) {
      const q = this.pending.shift();
      const ns = gl.getQueryParameter(q, gl.QUERY_RESULT);
      gl.deleteQuery(q);
      if (!disjoint && ns > 0) {
        this.sum += ns / 1e6;
        this.count++;
      }
    }
    const now = performance.now();
    if (now - this.lastReport > 500 && this.count) {
      this.ms = this.sum / this.count;
      this.sum = this.count = 0;
      this.lastReport = now;
    }
  }
}

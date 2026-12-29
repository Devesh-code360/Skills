/**
 * <popsicle-spin> — scroll-driven 360° frame sequence.
 * Steps through window.POPSICLE_FRAMES (base64 webp) as the page scrolls.
 *
 * mode="fixed"  (default) the popsicle rides along in the viewport, pinned,
 *               spinning from frame 0 at the top of the document to the last
 *               frame at the very bottom. Sits on top of the page, no clicks.
 * mode="pin"    classic version: the element is `height` tall and pins its
 *               canvas for that stretch of scroll.
 *
 * Attributes: mode, height (pin mode), size (canvas height), bottom, shadow.
 */
(function () {
  if (window.customElements && customElements.get('popsicle-spin')) return;

  class PopsicleSpin extends HTMLElement {
    connectedCallback() {
      if (this._built) return;
      this._built = true;

      const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
      const fixed = (this.getAttribute('mode') || 'fixed') !== 'pin';
      const cv = document.createElement('canvas');
      cv.style.filter = 'drop-shadow(' + (this.getAttribute('shadow') || '0 24px 34px rgba(25,32,29,0.30)') + ')';
      cv.style.aspectRatio = '488 / 1034';

      if (fixed) {
        this.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);bottom:' +
          (this.getAttribute('bottom') || '12vh') +
          ';z-index:40;pointer-events:none;display:block;line-height:0';
        cv.style.height = this.getAttribute('size') || 'min(62vh,calc(72vw * 2.12))';
        cv.style.width = 'auto';
        cv.style.maxWidth = '86vw';
        this.appendChild(cv);
      } else {
        this.style.display = 'block';
        this.style.position = 'relative';
        this.style.height = reduce ? '100vh' : (this.getAttribute('height') || '300vh');
        const stick = document.createElement('div');
        stick.style.cssText = 'position:sticky;top:0;height:100vh;display:grid;place-items:center';
        cv.style.height = this.getAttribute('size') || 'min(78vh,calc(86vw * 2.12))';
        cv.style.width = 'auto';
        cv.style.maxWidth = '90vw';
        stick.appendChild(cv);
        this.appendChild(stick);
      }

      const ctx = cv.getContext('2d');
      const frames = window.POPSICLE_FRAMES || [];
      const N = frames.length;
      const imgs = new Array(N), ok = new Array(N);
      let cur = -1, queued = false;

      const decode = idx => new Promise(res => {
        const im = new Image();
        im.onload = () => { imgs[idx] = im; ok[idx] = true; res(); };
        im.onerror = () => res();
        im.src = 'data:image/webp;base64,' + frames[idx];
      });

      const nearest = idx => {
        if (ok[idx]) return imgs[idx];
        for (let d = 1; d < N; d++) {
          const b = (idx + d) % N, a = (idx - d + N) % N;
          if (ok[b]) return imgs[b];
          if (ok[a]) return imgs[a];
        }
        return null;
      };

      const size = () => {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const r = cv.getBoundingClientRect();
        if (!r.width || !r.height) return;
        const w = Math.round(r.width * dpr), h = Math.round(r.height * dpr);
        if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; cur = -1; }
      };

      const paint = idx => {
        const im = nearest(idx);
        if (!im) return;
        const cw = cv.width, ch = cv.height;
        ctx.clearRect(0, 0, cw, ch);
        const s = Math.min(cw / im.naturalWidth, ch / im.naturalHeight);
        ctx.drawImage(im, (cw - im.naturalWidth * s) / 2, (ch - im.naturalHeight * s) / 2,
          im.naturalWidth * s, im.naturalHeight * s);
      };

      // Where the ride ends: the popsicle parks just above `stop-before`,
      // having completed exactly one full turn by the time it gets there.
      const stopScroll = top => {
        const sel = this.getAttribute('stop-before') || this.getAttribute('stopbefore');
        const target = sel && document.querySelector(sel);
        if (!target) {
          const doc = document.documentElement;
          return Math.max(1, (this._extHeight || doc.scrollHeight) - window.innerHeight);
        }
        const gap = parseFloat(this.getAttribute('gap') || '28');
        const b = parseFloat(getComputedStyle(this).bottom) || 0;
        const targetTopDoc = target.getBoundingClientRect().top + top;
        return Math.max(1, targetTopDoc - gap - window.innerHeight + b);
      };

      const update = () => {
        queued = false;
        size();
        let p;
        if (reduce) {
          p = 0;
        } else if (fixed) {
          const doc = document.documentElement;
          const top = Math.max(window.scrollY || 0, doc.scrollTop || 0, this._extTop || 0);
          const stop = stopScroll(top);
          p = Math.max(0, Math.min(1, top / stop));
          const overshoot = Math.max(0, top - stop);
          this.style.transform = 'translateX(-50%) translateY(' + (-overshoot) + 'px)';
        } else {
          const r = this.getBoundingClientRect();
          const travel = r.height - window.innerHeight;
          p = travel <= 0 ? 0 : Math.max(0, Math.min(1, -r.top / travel));
        }
        const idx = Math.min(N - 1, Math.floor(p * N));
        if (idx !== cur) { cur = idx; paint(idx); }
      };

      this._onScroll = e => {
        const t = e && e.target;
        if (t && t !== document && t.scrollTop != null && t.scrollHeight > t.clientHeight + 1) {
          this._extTop = t.scrollTop;
          this._extHeight = t.scrollHeight;
        }
        if (!queued) { queued = true; requestAnimationFrame(update); }
      };

      size();
      const coarse = [];
      for (let k = 0; k < N; k += 6) coarse.push(k);
      Promise.all(coarse.map(decode)).then(() => {
        this._onScroll();
        const rest = [];
        for (let m = 0; m < N; m++) if (!ok[m]) rest.push(m);
        return rest.reduce((c, n) => c.then(() => decode(n)), Promise.resolve());
      }).then(() => { cur = -1; this._onScroll(); });

      addEventListener('scroll', this._onScroll, { passive: true });
      document.addEventListener('scroll', this._onScroll, { passive: true, capture: true });
      addEventListener('resize', this._onScroll, { passive: true });
    }

    disconnectedCallback() {
      if (!this._onScroll) return;
      removeEventListener('scroll', this._onScroll);
      document.removeEventListener('scroll', this._onScroll, true);
      removeEventListener('resize', this._onScroll);
    }
  }

  customElements.define('popsicle-spin', PopsicleSpin);
})();

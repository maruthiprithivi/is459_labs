/* <yt-film video="YOUTUBE_ID" poster="poster.jpg" label="What happens when a broker stops"></yt-film>
   Shows a poster and a Play button. YouTube is contacted only after someone presses Play, and through youtube-nocookie.com.
   Before a film is uploaded, use src="film.mp4" in place of video="...".
   Events: "filmtime" with detail {time}. Method: seek(seconds). followFilm() below wires chapters and transcript to it. */
if (!customElements.get('yt-film')) {
  let api;
  const load = () => api ||= new Promise((ok, no) => {
    if (window.YT?.Player) return ok(window.YT);
    const was = window.onYouTubeIframeAPIReady; window.onYouTubeIframeAPIReady = () => { was?.(); ok(window.YT); };
    const s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; s.onerror = () => { api = null; no(new Error('YouTube did not load')); }; document.head.append(s);
  });
  customElements.define('yt-film', class extends HTMLElement {
    connectedCallback() {
      if (this.firstChild) return;
      const b = document.createElement('button'), label = this.getAttribute('label') || 'film'; b.type = 'button'; b.className = 'yt-play'; b.setAttribute('aria-label', 'Play ' + label);
      if (this.getAttribute('poster')) { const i = new Image(); i.src = this.getAttribute('poster'); i.alt = ''; i.loading = 'lazy'; b.append(i); }
      const s = document.createElement('span'); s.className = 'btn main'; s.textContent = 'Play'; b.append(s); b.onclick = () => this.start(); this.append(b);
    }
    async start(at = 0) {
      if (this.player || this.busy) return; this.busy = true; const id = this.getAttribute('video'), b = this.querySelector('button');
      const tell = (t) => this.dispatchEvent(new CustomEvent('filmtime', {bubbles: true, detail: {time: t}}));
      if (!id) {
        const v = document.createElement('video'); v.controls = true; v.playsInline = true; v.src = this.getAttribute('src'); v.poster = this.getAttribute('poster') || ''; v.setAttribute('aria-label', this.getAttribute('label') || '');
        v.addEventListener('timeupdate', () => tell(v.currentTime)); v.addEventListener('loadedmetadata', () => { if (at) v.currentTime = at; }, {once: true}); this.replaceChildren(v); this.player = {seekTo: (t) => { v.currentTime = t; }}; v.play().catch(() => {}); v.focus(); return;
      }
      b.querySelector('span').textContent = 'Loading';
      try {
        const YT = await load(), box = document.createElement('div'); this.replaceChildren(box);
        this.player = new YT.Player(box, {host: 'https://www.youtube-nocookie.com', videoId: id, width: '100%', height: '100%', playerVars: {autoplay: 1, playsinline: 1, rel: 0, cc_load_policy: 1, start: Math.floor(at)},
          events: {onStateChange: (e) => { clearInterval(this.timer); if (e.data === 1) this.timer = setInterval(() => tell(this.player.getCurrentTime()), 250); }}});
      } catch { this.busy = false; b.querySelector('span').textContent = 'Try again'; const a = document.createElement('a'); a.href = 'https://www.youtube.com/watch?v=' + encodeURIComponent(id); a.textContent = 'Watch on YouTube'; a.className = 'yt-link'; this.querySelector('.yt-link') || this.append(a); }
    }
    seek(t) { this.player ? this.player.seekTo(t, true) : this.start(t); tellNow(this, t); }
    disconnectedCallback() { clearInterval(this.timer); }
  });
  const tellNow = (el, t) => el.dispatchEvent(new CustomEvent('filmtime', {bubbles: true, detail: {time: t}}));
}
/* followFilm(film, {chapters: [[0, 'Title'], ...], transcript: [[0, 'Sentence'], ...], chaptersIn: el, transcriptIn: ulEl}) */
function followFilm(film, {chapters = [], transcript = [], chaptersIn, transcriptIn}) {
  const clock = (t) => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0'), last = (a, t) => a.reduce((r, x, i) => (t >= x[0] ? i : r), 0);
  const make = (list, into, li) => list.map(([t, text]) => { const b = document.createElement('button'), a = document.createElement(li ? 'span' : 'small'); b.type = 'button'; a.textContent = clock(t); b.append(a); if (li) { const s = document.createElement('span'); s.textContent = text; b.append(s); } else b.append(text); b.onclick = () => film.seek(t + 0.01); if (li) { const l = document.createElement('li'); l.append(b); into.append(l); } else into.append(b); return b; });
  const cs = chaptersIn ? make(chapters, chaptersIn, false) : [], ts = transcriptIn ? make(transcript, transcriptIn, true) : [];
  const show = (t) => { cs.forEach((b, i) => b.setAttribute('aria-pressed', i === last(chapters, t))); ts.forEach((b, i) => (i === last(transcript, t) ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'))); };
  film.addEventListener('filmtime', (e) => show(e.detail.time)); show(0);
}

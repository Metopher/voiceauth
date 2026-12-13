import { useEffect, useRef } from "react";

type Props = { stream: MediaStream | null };

const BARS = 36;

// Draws live microphone volume as bars, so the user can see they are being heard.
export default function LevelMeter({ stream }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d")!;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = canvas.clientWidth * ratio;
    canvas.height = canvas.clientHeight * ratio;

    const history: number[] = new Array(BARS).fill(0);
    // Colours come from the CSS tokens in styles.css, so a theme change reaches the meter.
    const css = getComputedStyle(canvas);
    const token = (name: string) => css.getPropertyValue(name).trim();
    const [idle, ink, accent] = [token("--line"), token("--ink"), token("--accent")];

    function draw(activeColor: string) {
      ctx.clearRect(0, 0, canvas!.width, canvas!.height);
      const gap = 3 * ratio;
      const barWidth = (canvas!.width - gap * (BARS - 1)) / BARS;
      history.forEach((level, i) => {
        const h = Math.max(3 * ratio, level * canvas!.height);
        ctx.fillStyle = level > 0.02 ? activeColor : idle;
        ctx.beginPath();
        ctx.roundRect(i * (barWidth + gap), (canvas!.height - h) / 2, barWidth, h, barWidth / 2);
        ctx.fill();
      });
    }

    if (!stream) {
      draw(ink);
      return;
    }

    // An AnalyserNode reads the microphone volume many times a second.
    const audio = new AudioContext();
    const analyser = audio.createAnalyser();
    analyser.fftSize = 512;
    audio.createMediaStreamSource(stream).connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);
    let frame = 0;

    function tick() {
      analyser.getByteTimeDomainData(samples);
      // Loudness = how far the waveform moves from the middle (128).
      let sum = 0;
      for (const s of samples) sum += ((s - 128) / 128) ** 2;
      const level = Math.min(1, Math.sqrt(sum / samples.length) * 4);
      history.shift();
      history.push(level);
      draw(accent);
      frame = requestAnimationFrame(tick);
    }
    tick();

    return () => {
      cancelAnimationFrame(frame);
      audio.close();
    };
  }, [stream]);

  return <canvas ref={canvasRef} className="meter" aria-hidden="true" />;
}

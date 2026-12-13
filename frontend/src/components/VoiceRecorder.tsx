import { useEffect, useState } from "react";
import { useAudioRecorder } from "../hooks/useAudioRecorder";
import LevelMeter from "./LevelMeter";

type Props = {
  onSubmit: (blob: Blob) => void;
  submitLabel?: string;
  maxSeconds?: number;
  disabled?: boolean;
};

const clock = (s: number) => `00:${String(s).padStart(2, "0")}`;

export default function VoiceRecorder({
  onSubmit,
  submitLabel = "Use this recording",
  maxSeconds = 10,
  disabled = false,
}: Props) {
  const { status, audioBlob, error, stream, startRecording, stopRecording, reset } =
    useAudioRecorder();
  const [seconds, setSeconds] = useState(0);
  const [audioUrl, setAudioUrl] = useState("");

  // timer while recording, auto-stops at maxSeconds
  useEffect(() => {
    if (status !== "recording") return;
    setSeconds(0);
    const id = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [status]);

  useEffect(() => {
    if (status === "recording" && seconds >= maxSeconds) stopRecording();
  }, [status, seconds, maxSeconds, stopRecording]);

  // create a playback URL for the recorded blob, and clean it up
  useEffect(() => {
    if (!audioBlob) {
      setAudioUrl("");
      return;
    }
    const url = URL.createObjectURL(audioBlob);
    setAudioUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [audioBlob]);

  const recording = status === "recording";

  return (
    <div className="recorder">
      {status !== "stopped" && (
        <div className="recorder-row">
          <button
            type="button"
            className={recording ? "rec-btn recording" : "rec-btn"}
            onClick={recording ? stopRecording : startRecording}
            disabled={disabled}
            aria-label={recording ? "Stop recording" : "Start recording"}
          >
            <span className="dot" />
          </button>
          <LevelMeter stream={stream} />
          <span className={recording ? "timer live" : "timer"}>
            {clock(recording ? seconds : 0)} / {clock(maxSeconds)}
          </span>
        </div>
      )}

      {status === "idle" && <p className="hint">Press the red button and start reading. Press it again when you finish.</p>}

      {status === "stopped" && audioUrl && (
        <>
          <audio controls src={audioUrl} />
          <div className="recorder-actions">
            <button type="button" className="btn" onClick={() => audioBlob && onSubmit(audioBlob)} disabled={disabled}>
              {submitLabel}
            </button>
            <button type="button" className="btn btn-ghost" onClick={reset}>
              Record again
            </button>
          </div>
        </>
      )}

      {error && <p className="error">{error}</p>}
    </div>
  );
}

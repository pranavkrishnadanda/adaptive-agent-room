import { avatarTone, initials } from "../lib/ui";

export default function AgentAvatar({ name, size = 40, speaking = false, muted = false }) {
  const dim = typeof size === "number" ? `${size}px` : size;
  return (
    <div
      className={`agent-avatar ${speaking ? "speaking-glow" : ""} ${muted ? "is-muted" : ""}`}
      style={{
        width: dim,
        height: dim,
        background: `linear-gradient(145deg, ${avatarTone(name)} 0%, #0a0f13 100%)`,
      }}
      aria-hidden
    >
      <span>{initials(name)}</span>
    </div>
  );
}

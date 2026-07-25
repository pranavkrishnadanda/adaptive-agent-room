const PALETTE = ["#0d2a30", "#2b4a5c", "#19343a", "#304b51", "#192929", "#486369"];

export function avatarTone(name = "") {
  let hash = 0;
  for (let i = 0; i < name.length; i += 1) hash = (hash + name.charCodeAt(i) * (i + 1)) % PALETTE.length;
  return PALETTE[hash];
}

export function initials(name = "") {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("") || "?";
}

export function modeStatus(mode) {
  switch (mode) {
    case "direct":
      return { label: "Direct reply", icon: "chat" };
    case "clarify":
      return { label: "Needs clarification", icon: "help" };
    case "research":
      return { label: "Checking sources, then discussing", icon: "travel_explore" };
    case "think":
      return { label: "Thinking together", icon: "psychology" };
    default:
      return { label: "Opening the room", icon: "hub" };
  }
}

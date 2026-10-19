const dateTimeFormatter = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "medium",
  timeStyle: "short",
});

/**
 * Formats a nullable lecture duration for compact cards.
 * @returns A human-readable duration, or the pending-state label.
 */
export function formatDuration(totalSeconds: number | null) {
  if (totalSeconds === null) return "Duration pending";

  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  return hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`;
}

/**
 * Formats a nullable byte count using the most readable binary unit.
 * @returns A rounded KB, MB, or GB label, or the missing-video label.
 */
export function formatBytes(bytes: number | null) {
  if (bytes === null) return "No video";
  if (bytes < 1024 ** 2) return `${Math.ceil(bytes / 1024)} KB`;
  if (bytes < 1024 ** 3) return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
  return `${(bytes / 1024 ** 3).toFixed(1)} GB`;
}

/**
 * Formats whole seconds as MM:SS or HH:MM:SS.
 * @returns A zero-padded playback timestamp.
 */
export function formatTimestamp(totalSeconds: number) {
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  return [hours, minutes, seconds]
    .filter((_, index) => hours > 0 || index > 0)
    .map((value) => String(value).padStart(2, "0"))
    .join(":");
}

/**
 * Formats an ISO date using the shared formatter to avoid one allocation per render.
 * @returns A localized Indian date and time label.
 */
export function formatDate(value: string) {
  return dateTimeFormatter.format(new Date(value));
}

"use client";

import { useRef, useState } from "react";
import {
  MediaPlayer,
  MediaProvider,
  type MediaPlayerInstance,
  type VideoMimeType,
} from "@vidstack/react";
import { DefaultVideoLayout, defaultLayoutIcons } from "@vidstack/react/player/layouts/default";

type LecturePlayerProps = {
  title: string;
  source?: string;
  contentType?: string;
  initialTime?: number;
  onTimeUpdate?: (seconds: number) => void;
};

function resolveVideoType(contentType: string): VideoMimeType {
  switch (contentType) {
    case "video/webm":
    case "video/3gp":
    case "video/ogg":
    case "video/avi":
    case "video/mpeg":
    case "video/object":
      return contentType;
    default:
      return "video/mp4";
  }
}

export function LecturePlayer({
  title,
  source,
  contentType = "video/mp4",
  initialTime = 0,
  onTimeUpdate,
}: LecturePlayerProps) {
  const player = useRef<MediaPlayerInstance>(null);
  const restoredProgress = useRef(false);
  const [playbackError, setPlaybackError] = useState<string>();

  if (!source) {
    return (
      <section className="grid aspect-video min-h-48 place-items-center overflow-hidden rounded-2xl bg-[#121827] p-6 text-center text-white shadow-lg sm:min-h-56 sm:rounded-3xl">
        <div>
          <span className="mx-auto grid size-14 place-items-center rounded-full bg-white/12 text-xl" aria-hidden="true">▶</span>
          <p className="mt-4 font-semibold">{title}</p>
          <p className="mt-1 text-sm text-white/60">Connect a lecture playback URL to start the player.</p>
        </div>
      </section>
    );
  }

  return (
    <MediaPlayer
      ref={player}
      title={title}
      src={{ src: source, type: resolveVideoType(contentType) }}
      viewType="video"
      preload="metadata"
      playsInline
      onCanPlay={() => {
        setPlaybackError(undefined);
        if (!restoredProgress.current && initialTime > 0 && player.current) {
          player.current.currentTime = initialTime;
        }
        restoredProgress.current = true;
      }}
      onError={(error) =>
        setPlaybackError(error.message || "The lecture video could not be loaded.")
      }
      onTimeUpdate={(detail) => onTimeUpdate?.(detail.currentTime)}
      className="relative aspect-video w-full overflow-hidden rounded-2xl bg-black shadow-lg sm:rounded-3xl"
    >
      <MediaProvider />
      <DefaultVideoLayout icons={defaultLayoutIcons} />
      {playbackError ? (
        <div
          className="absolute inset-0 z-50 grid place-items-center bg-[#121827] p-6 text-center text-white"
          role="alert"
        >
          <div>
            <p className="font-semibold">Video unavailable</p>
            <p className="mt-2 max-w-md text-sm text-white/70">
              {playbackError} Make sure the FastAPI backend is running, then reload this page.
            </p>
          </div>
        </div>
      ) : null}
    </MediaPlayer>
  );
}

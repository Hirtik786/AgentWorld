import React, { useEffect } from 'react';
import { Play, Pause, SkipBack, SkipForward, FastForward, Video } from 'lucide-react';
import { useSimulationStore } from '../../store/simulationStore';

export const PlaybackBar: React.FC = () => {
  const isPlaying = useSimulationStore((s) => s.isPlaying);
  const currentTime = useSimulationStore((s) => s.currentTime);
  const maxTime = useSimulationStore((s) => s.maxTime);
  const playbackSpeed = useSimulationStore((s) => s.playbackSpeed);
  const cameraDirector = useSimulationStore((s) => s.cameraDirectorEnabled);

  const togglePlay = useSimulationStore((s) => s.togglePlay);
  const scrubTo = useSimulationStore((s) => s.scrubTo);
  const setSpeed = useSimulationStore((s) => s.setSpeed);
  const toggleCameraDirector = useSimulationStore((s) => s.toggleCameraDirector);

  // Simulation tick loop
  useEffect(() => {
    if (!isPlaying) return;
    const interval = setInterval(() => {
      const step = 2 * playbackSpeed;
      if (currentTime + step >= maxTime) {
        scrubTo(maxTime);
        useSimulationStore.getState().pause();
      } else {
        scrubTo(currentTime + step);
      }
    }, 50);
    return () => clearInterval(interval);
  }, [isPlaying, currentTime, maxTime, playbackSpeed, scrubTo]);

  // Format integer seconds into Day X, HH:MM:SS
  const formatSimTime = (seconds: number) => {
    const days = Math.floor(seconds / 86400) + 1;
    const rem = seconds % 86400;
    const hrs = Math.floor(rem / 3600).toString().padStart(2, '0');
    const mins = Math.floor((rem % 3600) / 60).toString().padStart(2, '0');
    const secs = (rem % 60).toString().padStart(2, '0');
    return `Day ${days} · ${hrs}:${mins}:${secs}`;
  };

  return (
    <div className="absolute bottom-4 left-6 right-6 bg-slate-900/90 backdrop-blur-md border border-slate-800 rounded-xl px-6 py-3 shadow-2xl flex flex-col gap-2 z-20">
      {/* Time Scrub Slider */}
      <div className="flex items-center gap-4">
        <span className="text-xs font-mono text-cyan-400 font-semibold w-28">
          {formatSimTime(currentTime)}
        </span>
        <input
          type="range"
          min={0}
          max={maxTime}
          value={currentTime}
          onChange={(e) => scrubTo(Number(e.target.value))}
          className="flex-1 h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-cyan-500"
        />
        <span className="text-xs font-mono text-slate-400">
          Max: {formatSimTime(maxTime)}
        </span>
      </div>

      {/* Buttons Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={() => scrubTo(Math.max(0, currentTime - 30))}
            className="p-2 hover:bg-slate-800 rounded-lg text-slate-300 transition"
            title="Step Back 30s"
          >
            <SkipBack size={18} />
          </button>
          <button
            onClick={togglePlay}
            className="p-2.5 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg shadow transition"
          >
            {isPlaying ? <Pause size={18} /> : <Play size={18} />}
          </button>
          <button
            onClick={() => scrubTo(Math.min(maxTime, currentTime + 30))}
            className="p-2 hover:bg-slate-800 rounded-lg text-slate-300 transition"
            title="Step Forward 30s"
          >
            <SkipForward size={18} />
          </button>
        </div>

        {/* Speed Controls */}
        <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs font-mono">
          {[1, 4, 16].map((spd) => (
            <button
              key={spd}
              onClick={() => setSpeed(spd)}
              className={`px-2.5 py-1 rounded transition ${
                playbackSpeed === spd
                  ? 'bg-cyan-600 text-white font-bold'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {spd}x
            </button>
          ))}
        </div>

        {/* Camera Director Toggle */}
        <button
          onClick={toggleCameraDirector}
          className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
            cameraDirector
              ? 'bg-teal-950/80 border-teal-500/50 text-teal-300'
              : 'bg-slate-800 border-slate-700 text-slate-400'
          }`}
        >
          <Video size={14} />
          Auto-Director: {cameraDirector ? 'ON' : 'OFF'}
        </button>
      </div>
    </div>
  );
};

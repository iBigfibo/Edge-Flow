'use client';

interface Props {
  onClear: () => void;
  onUpload: () => void;
  hasMessages: boolean;
}

export default function Toolbar({ onClear, onUpload, hasMessages }: Props) {
  return (
    <div className="flex items-center gap-1">
      {/* Upload screenshot */}
      <button
        onClick={onUpload}
        title="Upload betting slip screenshot"
        className="p-1.5 rounded-md hover:bg-[#21262d] text-[#4d5966] hover:text-[#8b949e] transition-colors"
      >
        <svg width="15" height="15" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
      </button>

      {/* Clear chat */}
      {hasMessages && (
        <button
          onClick={onClear}
          title="Clear conversation"
          className="p-1.5 rounded-md hover:bg-[#21262d] text-[#4d5966] hover:text-[#8b949e] transition-colors"
        >
          <svg width="15" height="15" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      )}

      {/* Divider */}
      <div className="w-px h-4 bg-[#30363d] mx-1" />

      {/* API status */}
      <div className="flex items-center gap-1.5 text-[11px] font-mono text-[#4d5966] pr-1">
        <span className="w-1.5 h-1.5 rounded-full bg-[#00ff88]" />
        <span className="hidden sm:inline">Claude</span>
      </div>
    </div>
  );
}

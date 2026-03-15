'use client';

import { ChatMessage } from './EdgeFlowApp';

interface Props {
  message: ChatMessage;
}

// Strip <data> blocks from displayed text
function cleanContent(content: string): string {
  return content.replace(/<data[^>]*>[\s\S]*?<\/data>/g, '').trim();
}

// Minimal markdown-like renderer
function renderContent(text: string): React.ReactNode[] {
  const lines = text.split('\n');
  const result: React.ReactNode[] = [];
  let inTable = false;
  let tableRows: string[][] = [];

  const flushTable = () => {
    if (tableRows.length === 0) return;
    const headers = tableRows[0];
    const rows = tableRows.slice(2);
    result.push(
      <div key={`table-${result.length}`} className="overflow-x-auto my-3">
        <table className="w-full text-[12px] font-mono border-collapse">
          <thead>
            <tr className="border-b border-[#30363d]">
              {headers.map((h, i) => (
                <th key={i} className="text-left py-1.5 px-2 text-[#8b949e] font-400 whitespace-nowrap">{h.trim()}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.filter(r => r.length > 1).map((row, ri) => (
              <tr key={ri} className="border-b border-[#21262d] hover:bg-[#161b22] transition-colors">
                {row.map((cell, ci) => (
                  <td key={ci} className="py-1.5 px-2 text-[#e6edf3] whitespace-nowrap">{cell.trim()}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
    tableRows = [];
    inTable = false;
  };

  lines.forEach((line, i) => {
    // Table row
    if (line.startsWith('|')) {
      inTable = true;
      tableRows.push(line.split('|').filter(c => c !== ''));
      return;
    }
    if (inTable) flushTable();

    // Heading
    if (line.startsWith('### ')) {
      result.push(<h3 key={i} className="font-display font-700 text-[13px] text-[#e6edf3] mt-3 mb-1">{line.slice(4)}</h3>);
    } else if (line.startsWith('## ')) {
      result.push(<h2 key={i} className="font-display font-800 text-[14px] text-[#e6edf3] mt-4 mb-1.5">{line.slice(3)}</h2>);
    } else if (line.startsWith('# ')) {
      result.push(<h1 key={i} className="font-display font-800 text-[15px] text-[#00ff88] mt-4 mb-2">{line.slice(2)}</h1>);
    }
    // Bold + inline code inline
    else if (line.trim() === '') {
      result.push(<div key={i} className="h-2" />);
    }
    // Bullet
    else if (line.match(/^[-•*] /)) {
      const content = parseInline(line.slice(2));
      result.push(
        <div key={i} className="flex gap-2 items-start my-0.5">
          <span className="text-[#00ff88] mt-1 text-[8px]">◆</span>
          <span className="text-[13px] text-[#e6edf3] font-mono leading-relaxed">{content}</span>
        </div>
      );
    }
    // Numbered list
    else if (line.match(/^\d+\. /)) {
      const num = line.match(/^(\d+)\./)?.[1];
      const content = parseInline(line.replace(/^\d+\. /, ''));
      result.push(
        <div key={i} className="flex gap-2 items-start my-0.5">
          <span className="text-[#4d5966] font-mono text-[11px] mt-1 w-4 text-right flex-shrink-0">{num}.</span>
          <span className="text-[13px] text-[#e6edf3] font-mono leading-relaxed">{content}</span>
        </div>
      );
    }
    // Normal paragraph
    else {
      result.push(
        <p key={i} className="text-[13px] text-[#e6edf3] font-mono leading-relaxed my-0.5">
          {parseInline(line)}
        </p>
      );
    }
  });

  if (inTable) flushTable();
  return result;
}

function parseInline(text: string): React.ReactNode {
  const parts: React.ReactNode[] = [];
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  let last = 0;
  let match;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > last) parts.push(text.slice(last, match.index));
    const m = match[0];
    if (m.startsWith('**')) {
      parts.push(<strong key={match.index} className="text-[#e6edf3] font-700">{m.slice(2, -2)}</strong>);
    } else if (m.startsWith('`')) {
      parts.push(<code key={match.index} className="bg-[#21262d] text-[#00ff88] px-1 py-0.5 rounded text-[11px] font-mono">{m.slice(1, -1)}</code>);
    } else if (m.startsWith('*')) {
      parts.push(<em key={match.index} className="text-[#8b949e]">{m.slice(1, -1)}</em>);
    }
    last = match.index + m.length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

export default function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user';
  const displayContent = cleanContent(message.content);

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[75%] bg-[#21262d] border border-[#30363d] rounded-2xl rounded-tr-sm px-4 py-2.5">
          <p className="text-[13px] text-[#e6edf3] font-mono leading-relaxed whitespace-pre-wrap">{displayContent}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-2.5 items-start">
      {/* Avatar */}
      <div className="w-7 h-7 rounded-full bg-[#00ff88]/10 border border-[#00ff88]/20 flex items-center justify-center flex-shrink-0 mt-0.5">
        <span className="text-[9px] text-[#00ff88] font-mono font-700 tracking-tight">EF</span>
      </div>

      {/* Bubble */}
      <div className="flex-1 min-w-0">
        <div className="bg-[#161b22] border border-[#30363d] rounded-xl rounded-tl-sm px-4 py-3">
          {displayContent ? (
            <div>{renderContent(displayContent)}</div>
          ) : message.isStreaming ? (
            <span className="text-[13px] text-[#4d5966] font-mono cursor">Thinking</span>
          ) : null}

          {message.isStreaming && displayContent && (
            <span className="cursor" />
          )}
        </div>

        {/* Timestamp */}
        <span className="text-[10px] text-[#4d5966] font-mono ml-1 mt-1 block">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </span>
      </div>
    </div>
  );
}

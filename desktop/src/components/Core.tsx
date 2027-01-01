export default function Core({ busy, online }: { busy: boolean; online: boolean }) {
  const state = !online ? "Offline" : busy ? "Thinking" : "Ready";
  return (
    <div className={`core ${state.toLowerCase()}`}>
      <svg viewBox="-60 -60 120 120" aria-hidden="true">
        {[0, 60, 120].map(a => (
          <g key={a} transform={`rotate(${a})`}>
            <ellipse rx="52" ry="20" />
            <ellipse className="spark" rx="52" ry="20" pathLength="100" />
          </g>
        ))}
        <circle r="12" />
      </svg>
      <p role="status">{state}</p>
    </div>
  );
}

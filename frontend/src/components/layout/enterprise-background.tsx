"use client";

export function EnterpriseBackground() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 z-0 overflow-hidden">
      {/* Base gradient */}
      <div className="absolute inset-0 bg-gradient-to-b from-background via-[#071124] to-background" />

      {/* Aurora glow orbs */}
      <div
        className="glow-orb animate-aurora left-[-10%] top-[-15%] h-[45rem] w-[45rem]"
        style={{ background: "radial-gradient(circle, rgb(66 133 244 / 0.14), transparent 65%)" }}
      />
      <div
        className="glow-orb animate-aurora bottom-[-20%] right-[-10%] h-[40rem] w-[40rem]"
        style={{ background: "radial-gradient(circle, rgb(6 182 212 / 0.10), transparent 65%)", animationDelay: "-6s" }}
      />
      <div
        className="glow-orb animate-aurora left-[35%] top-[45%] h-[32rem] w-[32rem]"
        style={{ background: "radial-gradient(circle, rgb(139 92 246 / 0.07), transparent 65%)", animationDelay: "-12s" }}
      />

      {/* Grid overlay */}
      <div className="bg-grid absolute inset-0" />

      {/* Noise texture */}
      <div className="bg-noise absolute inset-0" />
    </div>
  );
}

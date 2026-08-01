"use client";

import { Lock, Mail, Eye, EyeOff, Play, Shield, BarChart3, Camera, Plane, Radio, Bot, HeartPulse } from "lucide-react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { DEMO_MODE, apiClient, setAccessToken } from "@/lib/api-client";

const features = [
  { icon: Plane, label: "Autonomous", sublabel: "Drone Operations" },
  { icon: Camera, label: "AI-Powered", sublabel: "Inspections" },
  { icon: BarChart3, label: "Real-Time", sublabel: "Analytics" },
  { icon: Shield, label: "Enterprise", sublabel: "Security" },
];

const liveStats = [
  { icon: Plane, label: "Drones Online", value: "24" },
  { icon: Radio, label: "Mission Planner", value: "Connected" },
  { icon: Bot, label: "AI Agents Active", value: "7" },
  { icon: HeartPulse, label: "System Health", value: "99.4%" },
];

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    if (DEMO_MODE) {
      createDemoSession(email);
      return;
    }

    try {
      const { data } = await apiClient.post("/auth/login", { email, password });
      setAccessToken(data.access_token);
      if (data.user) {
        sessionStorage.setItem("user", JSON.stringify(data.user));
      }
      if (rememberMe) {
        localStorage.setItem("remembered_email", email);
      } else {
        localStorage.removeItem("remembered_email");
      }
      router.push("/dashboard");
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message || "Login failed. Please try again.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const createDemoSession = (emailValue: string) => {
    const demoUser = {
      id: "demo-user",
      email: emailValue || "demo@aerotwin.ai",
      display_name: "Demo User",
      role: "admin",
      region: null,
      avatar_url: null,
      is_active: true,
      last_login_at: new Date().toISOString(),
      created_at: new Date().toISOString(),
      demo: true,
    };
    setAccessToken("demo-token");
    sessionStorage.setItem("user", JSON.stringify(demoUser));
    if (rememberMe) {
      localStorage.setItem("remembered_email", email);
    } else {
      localStorage.removeItem("remembered_email");
    }
    router.push("/dashboard");
  };

  return (
    <div className="flex min-h-screen bg-[#F8FAFD]">
      {/* ── Left Panel (Hero) ───────────────────────────────────── */}
      <div className="relative hidden w-[60%] overflow-hidden lg:flex">
        {/* Light background */}
        <div className="absolute inset-0 bg-gradient-to-br from-[#E8F0FE] via-[#F8FAFD] to-[#D2E3FC]" />

        {/* AI Network lines + radar rings overlay (8-12% opacity) */}
        <svg className="absolute inset-0 h-full w-full" viewBox="0 0 800 600" preserveAspectRatio="xMidYMid slice" aria-hidden>
          <defs>
            <radialGradient id="node-glow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#4285F4" stopOpacity="0.5" />
              <stop offset="100%" stopColor="#4285F4" stopOpacity="0" />
            </radialGradient>
          </defs>
          {[
            [120, 80], [280, 140], [450, 90], [620, 160], [750, 100],
            [80, 250], [200, 300], [380, 280], [550, 320], [700, 260],
            [150, 420], [320, 380], [500, 440], [680, 400],
          ].map(([x, y], i) => (
            <g key={`n${i}`}>
              <circle cx={x} cy={y} r="18" fill="url(#node-glow)" opacity="0.3" />
              <circle cx={x} cy={y} r="2.5" fill="#4285F4" opacity="0.45" />
            </g>
          ))}
          {[
            [120, 80, 280, 140], [280, 140, 450, 90], [450, 90, 620, 160], [620, 160, 750, 100],
            [80, 250, 200, 300], [200, 300, 380, 280], [380, 280, 550, 320], [550, 320, 700, 260],
            [150, 420, 320, 380], [320, 380, 500, 440], [500, 440, 680, 400],
            [120, 80, 80, 250], [280, 140, 200, 300], [450, 90, 380, 280],
            [620, 160, 550, 320], [750, 100, 700, 260],
            [200, 300, 150, 420], [380, 280, 320, 380], [550, 320, 500, 440],
          ].map(([x1, y1, x2, y2], i) => (
            <line key={`l${i}`} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#4285F4" strokeWidth="1" opacity="0.1" />
          ))}
          <circle cx="400" cy="280" r="130" fill="none" stroke="#4285F4" strokeWidth="0.75" opacity="0.12" />
          <circle cx="400" cy="280" r="210" fill="none" stroke="#4285F4" strokeWidth="0.6" opacity="0.09" />
          <circle cx="400" cy="280" r="290" fill="none" stroke="#4285F4" strokeWidth="0.5" opacity="0.06" />
        </svg>

        {/* Top-left branding */}
        <div className="absolute left-8 top-8 z-20">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#4285F4] shadow-sm">
              <span className="text-sm font-bold text-white">AT</span>
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-[#202124]">AEROTWIN AI</h1>
              <p className="text-xs text-[#5F6368]">Autonomous Infrastructure Intelligence Platform</p>
            </div>
          </div>
        </div>

        {/* Drone hero image (70-80% of panel, full drone, no crop) */}
        <div className="absolute inset-0 z-10 flex items-center justify-center">
          {/* Soft blue radial glow behind the drone */}
          <div
            className="absolute left-1/2 top-1/2 h-[55%] w-[70%] -translate-x-1/2 -translate-y-1/2 rounded-full"
            style={{
              background:
                "radial-gradient(ellipse at center, rgba(66,133,244,0.22) 0%, rgba(66,133,244,0.10) 45%, transparent 70%)",
            }}
          />
          <div className="relative h-[76%] w-[86%]">
            <Image
              src="/images/login-drone.png"
              alt="AeroTwin AI autonomous inspection drone"
              fill
              priority
              sizes="(max-width: 1024px) 0px, 60vw"
              className="object-contain"
            />
          </div>
        </div>

        {/* Bottom: floating status card + feature bar */}
        <div className="absolute bottom-6 left-6 right-6 z-20 flex flex-col gap-4">
          {/* Live status card */}
          <div className="mx-auto w-full max-w-2xl rounded-2xl border border-white/70 bg-white/80 px-6 py-4 shadow-lg backdrop-blur-md">
            <div className="mb-3 flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#34A853] opacity-60" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-[#34A853]" />
              </span>
              <span className="text-xs font-semibold uppercase tracking-wider text-[#5F6368]">
                Live System Status
              </span>
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {liveStats.map((s) => (
                <div
                  key={s.label}
                  className="flex items-center gap-2.5 rounded-xl px-2.5 py-1.5 transition-all duration-200 hover:-translate-y-0.5 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#4285F4]/10 text-[#4285F4]">
                    <s.icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-bold leading-tight tabular-nums text-[#202124]">{s.value}</p>
                    <p className="truncate text-[10px] text-[#5F6368]">{s.label}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Feature cards */}
          <div className="mx-auto w-full max-w-2xl rounded-2xl border border-white/70 bg-white/70 px-6 py-4 shadow-lg backdrop-blur-md">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {features.map((f) => (
                <div
                  key={f.label}
                  className="group flex items-center gap-2.5 rounded-xl px-2.5 py-2 transition-all duration-200 hover:-translate-y-0.5 hover:bg-white hover:shadow-sm"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#4285F4]/10 text-[#4285F4] transition-colors group-hover:bg-[#4285F4]/20">
                    <f.icon className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold leading-tight text-[#202124]">{f.label}</p>
                    <p className="truncate text-[10px] text-[#5F6368]">{f.sublabel}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* ── Right Panel (Login Card) ────────────────────────────── */}
      <div className="flex w-full items-center justify-center px-6 py-12 lg:w-[40%]">
        <div className="w-full max-w-[400px] space-y-8">
          {/* Logo (visible on mobile/tablet) */}
          <div className="flex flex-col items-center gap-3 lg:hidden">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#4285F4] shadow-sm">
              <span className="text-lg font-bold text-white">AT</span>
            </div>
            <div className="text-center">
              <h1 className="text-2xl font-bold tracking-tight text-[#202124]">AeroTwin AI</h1>
              <p className="mt-1 text-sm text-[#5F6368]">Autonomous Infrastructure Intelligence</p>
            </div>
          </div>

          {/* Desktop logo */}
          <div className="hidden flex-col items-center gap-3 lg:flex">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#4285F4] shadow-sm">
              <span className="text-lg font-bold text-white">AT</span>
            </div>
            <div className="text-center">
              <h1 className="text-2xl font-bold tracking-tight text-[#202124]">AeroTwin AI</h1>
              <p className="mt-1 text-sm text-[#5F6368]">Autonomous Infrastructure Intelligence</p>
            </div>
          </div>

          {/* Login card */}
          <div className="rounded-3xl border border-[#E5E7EB] bg-white p-8 shadow-[0_4px_12px_0_rgb(0_0_0/0.05),0_12px_32px_-4px_rgb(0_0_0/0.08)]">
            {DEMO_MODE && (
              <div className="mb-5 rounded-2xl border border-[#FBBC05]/40 bg-[#FBBC05]/10 px-4 py-3">
                <p className="text-sm font-semibold text-[#202124]">🟢 Demo Mode Active</p>
                <p className="mt-0.5 text-xs text-[#5F6368]">
                  Any email and password will sign you in instantly. No account required.
                </p>
              </div>
            )}
            <form onSubmit={handleSubmit} className="space-y-5">
              {error && (
                <div className="rounded-2xl bg-[#EA4335]/10 px-4 py-3 text-sm font-medium text-[#EA4335]">
                  {error}
                </div>
              )}

              {/* Email */}
              <div className="space-y-1.5">
                <label htmlFor="email" className="block text-sm font-medium text-[#202124]">
                  Email
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#9AA0A6]" />
                  <input
                    id="email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="admin@aerotwin.ai"
                    className="h-11 w-full rounded-xl border border-[#E5E7EB] bg-white pl-10 pr-4 text-sm text-[#202124] placeholder:text-[#9AA0A6] transition-all duration-150 hover:border-[#9AA0A6]/50 focus:border-[#4285F4] focus:outline-none focus:ring-2 focus:ring-[#4285F4]/20"
                  />
                </div>
              </div>

              {/* Password */}
              <div className="space-y-1.5">
                <label htmlFor="password" className="block text-sm font-medium text-[#202124]">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#9AA0A6]" />
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="h-11 w-full rounded-xl border border-[#E5E7EB] bg-white pl-10 pr-11 text-sm text-[#202124] placeholder:text-[#9AA0A6] transition-all duration-150 hover:border-[#9AA0A6]/50 focus:border-[#4285F4] focus:outline-none focus:ring-2 focus:ring-[#4285F4]/20"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-[#9AA0A6] transition-colors hover:text-[#5F6368]"
                    tabIndex={-1}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {/* Remember me + Forgot */}
              <div className="flex items-center justify-between">
                <label className="flex cursor-pointer items-center gap-2">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="h-4 w-4 rounded border-[#E5E7EB] text-[#4285F4] accent-[#4285F4] focus:ring-[#4285F4]/20"
                  />
                  <span className="text-sm text-[#5F6368]">Remember me</span>
                </label>
                <button
                  type="button"
                  className="text-sm font-medium text-[#4285F4] transition-colors hover:text-[#3367D6]"
                >
                  Forgot password?
                </button>
              </div>

              {/* Sign In button */}
              <button
                type="submit"
                disabled={loading}
                className="flex h-12 w-full items-center justify-center gap-2 rounded-full bg-[#4285F4] text-sm font-medium text-white shadow-[0_1px_3px_0_rgb(0_0_0/0.08),0_4px_12px_-2px_rgb(66_133_244/0.2)] transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#3367D6] hover:shadow-[0_2px_8px_0_rgb(0_0_0/0.08),0_8px_24px_-4px_rgb(66_133_244/0.35)] active:scale-[0.98] disabled:opacity-50 disabled:hover:translate-y-0"
              >
                {loading ? (
                  <div className="h-5 w-5 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                ) : (
                  <Lock className="h-4 w-4" />
                )}
                {loading ? "Signing in..." : "Sign in"}
              </button>
            </form>

            {/* Divider */}
            <div className="my-6 flex items-center gap-4">
              <div className="h-px flex-1 bg-[#E5E7EB]" />
              <span className="text-xs font-medium text-[#9AA0A6]">OR</span>
              <div className="h-px flex-1 bg-[#E5E7EB]" />
            </div>

            {/* View Demo button */}
            <button
              type="button"
              onClick={() => router.push("/demo")}
              className="flex h-12 w-full items-center justify-center gap-2 rounded-full border border-[#E5E7EB] bg-white text-sm font-medium text-[#202124] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#4285F4]/40 hover:bg-[#4285F4]/[0.04] hover:shadow-sm active:scale-[0.98]"
            >
              <Play className="h-4 w-4 text-[#4285F4]" />
              View Demo
            </button>
          </div>

          {/* Footer */}
          <p className="text-center text-sm text-[#5F6368]">
            New to AeroTwin AI?{" "}
            <button
              type="button"
              className="font-medium text-[#4285F4] transition-colors hover:text-[#3367D6]"
            >
              Contact administrator
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}

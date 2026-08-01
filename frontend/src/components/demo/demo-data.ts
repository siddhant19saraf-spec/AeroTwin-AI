export const systemStats = [
  { label: "Connected Drones", value: 24, suffix: "" },
  { label: "Towers Monitored", value: 342, suffix: "" },
  { label: "System Health", value: 99.4, suffix: "%", decimals: 1 },
  { label: "AI Agents Running", value: 7, suffix: "" },
  { label: "Active Missions", value: 2, suffix: "" },
];

export const tourFeatures = [
  {
    title: "Drone Operations",
    description:
      "Fully autonomous drone missions with intelligent routing, obstacle avoidance, and precision landing on telecom infrastructure.",
    icon: "drone",
    highlights: ["Autonomous takeoff & landing", "Obstacle avoidance", "Precision positioning ±2cm"],
    stats: [{ label: "Sorties", value: "1,240+" }, { label: "Success Rate", value: "98.7%" }],
  },
  {
    title: "Mission Planner",
    description:
      "Plan complex multi-waypoint inspection routes on an interactive map with geofencing, altitude profiles, and safety constraints.",
    icon: "route",
    highlights: ["Interactive waypoint editing", "Geofence enforcement", "Weather-aware routing"],
    stats: [{ label: "Planned Today", value: "12" }, { label: "Avg Duration", value: "24m" }],
  },
  {
    title: "Vision AI",
    description:
      "Real-time computer vision powered by YOLO and Gemini models detects defects, corrosion, and structural anomalies from drone footage.",
    icon: "camera",
    highlights: ["YOLO object detection", "Gemini visual analysis", "Anomaly classification"],
    stats: [{ label: "Defects Found", value: "47" }, { label: "Accuracy", value: "96.2%" }],
  },
  {
    title: "Digital Twin",
    description:
      "Live 3D digital replicas of every tower, updated continuously with sensor data, inspection findings, and structural health.",
    icon: "box",
    highlights: ["Real-time sync", "Versioned history", "Predictive modeling"],
    stats: [{ label: "Twins Active", value: "342" }, { label: "Sync Delay", value: "<1s" }],
  },
  {
    title: "Predictive Maintenance",
    description:
      "ML models forecast component failure and remaining useful life, scheduling maintenance before failures impact the network.",
    icon: "wrench",
    highlights: ["RUL forecasting", "Failure probability", "Maintenance scheduling"],
    stats: [{ label: "Fleet RUL", value: "186d" }, { label: "Confidence", value: "94%" }],
  },
  {
    title: "Fleet Management",
    description:
      "Monitor battery, GPS, and health of the entire drone fleet with automatic charge scheduling and hangar operations.",
    icon: "fleet",
    highlights: ["Fleet health monitoring", "Auto-charge scheduling", "Drone assignment"],
    stats: [{ label: "Fleet Size", value: "24" }, { label: "Avg Battery", value: "76%" }],
  },
  {
    title: "Mission Control",
    description:
      "Command center with live telemetry, video feeds, and mission oversight for multi-drone operations with failover safety.",
    icon: "monitor",
    highlights: ["Multi-drone view", "Live video feeds", "Emergency protocols"],
    stats: [{ label: "Concurrent", value: "8" }, { label: "Uptime", value: "99.98%" }],
  },
  {
    title: "Executive Dashboard",
    description:
      "Executive-level insights with risk heatmaps, KPIs, and AI-generated reports for stakeholders and board presentations.",
    icon: "chart",
    highlights: ["KPI automation", "Risk heatmaps", "AI insights"],
    stats: [{ label: "Reports", value: "Auto" }, { label: "Refresh", value: "5m" }],
  },
];

export const droneSim = {
  battery: 76,
  gps: "28.6139° N, 77.2090° E",
  altitude: 84,
  speed: 11.4,
  heading: 274,
  progress: 68,
  signal: -52,
  latency: 38,
  mission: "Tower A-127 Structural Inspection",
  nextWaypoint: "WP-04 · Tower Base",
  remaining: 420,
  eta: "12:04",
};

export const agents = [
  {
    name: "Mission Agent",
    role: "Flight Operations Orchestration",
    status: "active",
    confidence: 97,
    task: "Executing waypoint 4 of 9 — Tower A-127 approach",
    progress: 68,
    icon: "route",
  },
  {
    name: "Vision Agent",
    role: "Defect Detection & Classification",
    status: "active",
    confidence: 96,
    task: "Analyzing structural scan — crack candidate detected",
    progress: 82,
    icon: "camera",
  },
  {
    name: "Prediction Agent",
    role: "RUL & Failure Forecasting",
    status: "active",
    confidence: 94,
    task: "Updating RUL model for M-034 gearbox assembly",
    progress: 55,
    icon: "brain",
  },
  {
    name: "Digital Twin Agent",
    role: "Twin Synchronization",
    status: "active",
    confidence: 99,
    task: "Syncing 12 tower twins with inspection data",
    progress: 91,
    icon: "box",
  },
  {
    name: "Safety Agent",
    role: "Compliance & Geofence Monitoring",
    status: "idle",
    confidence: 99,
    task: "Monitoring airspace — all clear",
    progress: 100,
    icon: "shield",
  },
  {
    name: "Fleet Agent",
    role: "Drone Battery & Scheduling",
    status: "active",
    confidence: 93,
    task: "Queuing charge cycle for Drone D-07",
    progress: 40,
    icon: "fleet",
  },
];

export const telemetryHistory = [
  { t: "09:40", altitude: 82, battery: 78, speed: 11.2, signal: -54, latency: 41 },
  { t: "09:42", altitude: 85, battery: 77, speed: 12.0, signal: -53, latency: 39 },
  { t: "09:44", altitude: 84, battery: 77, speed: 11.8, signal: -55, latency: 40 },
  { t: "09:46", altitude: 83, battery: 76, speed: 11.5, signal: -52, latency: 38 },
  { t: "09:48", altitude: 86, battery: 76, speed: 11.4, signal: -52, latency: 38 },
  { t: "09:50", altitude: 84, battery: 75, speed: 11.6, signal: -53, latency: 39 },
  { t: "09:52", altitude: 85, battery: 75, speed: 11.3, signal: -51, latency: 37 },
  { t: "09:54", altitude: 84, battery: 74, speed: 11.7, signal: -52, latency: 38 },
];

export const twinData = {
  health: 87.3,
  predicted: 82.1,
  findings: [
    { label: "Structural crack detected", severity: "High", detail: "G-089 · South leg · 3mm" },
    { label: "Corrosion on anchor bolts", severity: "Medium", detail: "K-211 · Base plate" },
    { label: "Antenna bracket loose", severity: "Low", detail: "S-056 · Top mount" },
    { label: "Cable harness wear", severity: "Medium", detail: "M-034 · Mid section" },
  ],
  history: [88, 87, 88, 87, 88, 87, 87, 87, 88, 87, 87, 87, 88, 87, 87, 87, 87, 88, 87, 87],
};

export const predictiveData = {
  risk: 72,
  rul: 186,
  failureProbability: 34.8,
  components: [
    { name: "Structural Girder", risk: 82, rul: "42 days", action: "Reinforce within 2 weeks" },
    { name: "Bearing Assembly", risk: 71, rul: "96 days", action: "Lubrication & inspection" },
    { name: "Antenna Feed Cable", risk: 64, rul: "141 days", action: "Replace cable harness" },
    { name: "Bolt Joint Cluster", risk: 58, rul: "210 days", action: "Torque re-check" },
  ],
  recommendation: "Schedule structural reinforcement for Tower M-034 within 14 days. Predicted failure probability rises to 61% beyond 30 days.",
  confidence: 94,
};

export const techStack = [
  { name: "Google ADK", category: "Agent Framework", desc: "Agent Development Kit", color: "#4285F4", icon: "spark" },
  { name: "Gemini", category: "LLM", desc: "Gemini 2.5 multimodal", color: "#8E24AA", icon: "spark" },
  { name: "Vertex AI", category: "ML Platform", desc: "Model deployment & tuning", color: "#4285F4", icon: "cloud" },
  { name: "FastAPI", category: "Backend", desc: "Async Python API", color: "#34A853", icon: "server" },
  { name: "Next.js 15", category: "Frontend", desc: "App Router + RSC", color: "#202124", icon: "code" },
  { name: "PostgreSQL", category: "Database", desc: "Relational store", color: "#4285F4", icon: "database" },
  { name: "Redis", category: "Cache", desc: "Realtime state", color: "#EA4335", icon: "zap" },
  { name: "Docker", category: "Infra", desc: "Containerization", color: "#4285F4", icon: "container" },
  { name: "OpenCV", category: "Vision", desc: "Image processing", color: "#5F6368", icon: "camera" },
  { name: "YOLO", category: "Detection", desc: "Object detection", color: "#34A853", icon: "target" },
  { name: "MAVSDK", category: "Drone SDK", desc: "PX4 communication", color: "#EA4335", icon: "drone" },
  { name: "PX4", category: "Flight Stack", desc: "Autopilot firmware", color: "#8E24AA", icon: "plane" },
];

export const architectureFlow = [
  { label: "Drone Fleet", sub: "PX4 · MAVSDK", icon: "drone" },
  { label: "Mission Planner", sub: "Waypoints · Geofence", icon: "route" },
  { label: "Telemetry Gateway", sub: "MAVLink over WebSocket", icon: "radio" },
  { label: "FastAPI Core", sub: "REST · Event Bus · Auth", icon: "server" },
  { label: "Google ADK Agents", sub: "7 Agents · Gemini", icon: "bot" },
  { label: "Vision AI", sub: "YOLO · OpenCV", icon: "camera" },
  { label: "Digital Twin Engine", sub: "Versioned 3D State", icon: "box" },
  { label: "Analytics & Dashboard", sub: "Next.js · Charts", icon: "chart" },
];

export const timelineEvents = [
  { time: "09:40", event: "Takeoff cleared", detail: "Drone D-07 departs hangar H2", status: "done" },
  { time: "09:44", event: "Waypoint 1 reached", detail: "Tower A-127 south approach", status: "done" },
  { time: "09:52", event: "Vision scan complete", detail: "12m sweep · 4 findings", status: "done" },
  { time: "09:58", event: "Waypoint 4 reached", detail: "Tower base · landing pad L2", status: "active" },
  { time: "10:06", event: "Return to hangar", detail: "Auto-RTL · battery 40%", status: "pending" },
  { time: "10:12", event: "Mission report", detail: "AI summary auto-generated", status: "pending" },
];

export const links = {
  github: "https://github.com/aerotwin-ai/aerotwin-ai",
  docs: "https://docs.aerotwin.ai",
  presentation: "https://docs.aerotwin.ai/presentation",
  architecture: "https://docs.aerotwin.ai/architecture",
};

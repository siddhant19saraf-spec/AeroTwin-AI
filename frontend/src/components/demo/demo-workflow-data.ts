import {
  Bot,
  Camera,
  ClipboardCheck,
  FileText,
  LayoutGrid,
  MapPin,
  Plane,
  Zap,
  Bell,
  Users,
} from "lucide-react";

export type WorkflowStep = {
  step: number;
  icon: React.ElementType;
  title: string;
  shortDescription: string;
  buttonLabel?: string;
  status: "ready" | "active" | "complete";
  details: string[];
  modal: {
    overview: string;
    architecture: string;
    livePreview: string;
    expectedOutput: string;
    technologyUsed: string[];
    businessValue: string[];
  };
};

export const workflowSteps: WorkflowStep[] = [
  {
    step: 1,
    icon: MapPin,
    title: "PLAN MISSION",
    shortDescription:
      "Define flight parameters, auto-generate waypoints, set altitude/speed, and validate flight safety.",
    status: "ready",
    details: ["Mission Planner", "Auto Waypoints", "Altitude", "Speed", "Flight Validation"],
    buttonLabel: "Open Mission Planner",
    modal: {
      overview:
        "Mission planning is the foundation of every autonomous drone inspection. Operators define the flight area, altitude, and speed while the system auto-generates optimal waypoints and enforces geofence safety constraints.",
      architecture:
        "Web client → Mission Planner UI → FastAPI mission service → ADK Mission Agent → Flight planning engine → drone upload.",
      livePreview:
        "Interactive map with draggable waypoints, altitude profile graph, and real-time validation feedback.",
      expectedOutput:
        "Validated mission file with N waypoints, safety clearance, and estimated flight duration.",
      technologyUsed: ["Next.js App Router", "Mapbox GL", "FastAPI", "Google ADK", "PX4"],
      businessValue: [
        "Reduces mission setup time from hours to minutes",
        "Eliminates human error in waypoint generation",
        "Ensures regulatory compliance via geofence enforcement",
      ],
    },
  },
  {
    step: 2,
    icon: Plane,
    title: "AUTONOMOUS LAUNCH",
    shortDescription:
      "Drone performs pre-flight checks, achieves GPS lock, and launches autonomously with live system health monitoring.",
    status: "active",
    details: ["GPS Lock", "Battery", "System Health", "Mission Ready", "Animated Drone"],
    buttonLabel: "Launch Mission",
    modal: {
      overview:
        "Once the mission is validated, the drone performs automated pre-flight checks, achieves GPS lock, and executes autonomous takeoff with continuous system health monitoring.",
      architecture:
        "Drone PX4 autopilot → MAVSDK bridge → Telemetry gateway → FastAPI core → ADK Safety Agent.",
      livePreview:
        "Real-time drone animation with live telemetry overlay showing battery, GPS, and altitude.",
      expectedOutput:
        "Drone airborne, mission started, telemetry streaming at 10Hz.",
      technologyUsed: ["PX4", "MAVSDK", "MAVLink", "FastAPI", "Google ADK"],
      businessValue: [
        "Zero human intervention during takeoff",
        "Continuous safety monitoring prevents accidents",
        "Automated pre-flight reduces equipment damage risk",
      ],
    },
  },
  {
    step: 3,
    icon: Camera,
    title: "DATA CAPTURE",
    shortDescription:
      "Drone captures multi-modal sensor data: RGB, thermal, LiDAR, and live telemetry during autonomous flight.",
    status: "complete",
    details: ["RGB", "Thermal", "LiDAR", "Telemetry", "Live Progress"],
    modal: {
      overview:
        "The drone captures multi-modal sensor data including high-resolution RGB imagery, thermal video, and LiDAR point clouds, while simultaneously streaming real-time telemetry.",
      architecture:
        "Multi-sensor array → Onboard compute → Edge processing → Telemetry gateway → Storage + Vision pipeline.",
      livePreview:
        "Live feed thumbnails for each sensor type with progress bars and data rate indicators.",
      expectedOutput:
        "2GB+ of structured sensor data, 1000+ images, complete telemetry log.",
      technologyUsed: ["Sony RGB camera", "FLIR thermal", "Velodyne LiDAR", "NVIDIA Jetson", "MAVLink"],
      businessValue: [
        "Complete infrastructure coverage in a single flight",
        "Multi-sensor fusion increases defect detection accuracy",
        "Real-time telemetry enables immediate anomaly response",
      ],
    },
  },
  {
    step: 4,
    icon: Bot,
    title: "AI ANALYSIS",
    shortDescription:
      "Google ADK Vision Agent processes sensor data with YOLO and Gemini models to detect cracks, corrosion, and anomalies.",
    status: "complete",
    details: ["Crack Detection", "Corrosion", "Loose Bolt", "Vegetation", "Confidence", "Bounding Boxes"],
    modal: {
      overview:
        "The Google ADK Vision Agent applies YOLO object detection and Gemini 2.5 multimodal analysis to identify defects, classify anomalies, and generate confidence-scored bounding boxes.",
      architecture:
        "Sensor data → Vision pipeline (YOLO) → ADK Vision Agent → Gemini analysis → Findings database.",
      livePreview:
        "Live bounding box overlay on inspection images with confidence scores and defect classification.",
      expectedOutput:
        "50+ findings with severity levels, confidence scores, and annotated images.",
      technologyUsed: ["YOLOv11", "OpenCV", "Google ADK", "Gemini 2.5", "Vertex AI"],
      businessValue: [
        "Detects defects invisible to human inspectors",
        "Consistent, objective analysis across all inspections",
        "70% faster than manual review processes",
      ],
    },
  },
  {
    step: 5,
    icon: LayoutGrid,
    title: "DIGITAL TWIN",
    shortDescription:
      "3D digital twin of the infrastructure is continuously updated with inspection findings, sensor data, and health scores.",
    status: "complete",
    details: ["3D Tower", "Asset Health", "Historical Comparison", "Live Sync"],
    modal: {
      overview:
        "The Digital Twin Agent maintains a live 3D replica of every infrastructure asset, updated in real-time with inspection findings, sensor readings, and predictive health scores.",
      architecture:
        "ADK Digital Twin Agent → 3D engine → Findings sync → Health models → Version control.",
      livePreview:
        "Interactive 3D model with color-coded health status and clickable asset components.",
      expectedOutput:
        "Fully synchronized digital twin with current health score and inspection history.",
      technologyUsed: ["Google ADK", "Three.js", "PostGIS", "Redis", "WebSocket sync"],
      businessValue: [
        "Single source of truth for asset condition",
        "Enables predictive maintenance scheduling",
        "Reduces on-site inspection costs by 60%",
      ],
    },
  },
  {
    step: 6,
    icon: FileText,
    title: "REPORTS",
    shortDescription:
      "AI-generated inspection reports with risk scores, executive summaries, and PDF export for stakeholders.",
    status: "complete",
    details: ["Inspection Report", "Risk Score", "PDF Export", "Executive Summary"],
    modal: {
      overview:
        "The Report Agent aggregates all findings, analysis results, and digital twin updates into AI-generated inspection reports with risk scores and executive summaries.",
      architecture:
        "Findings DB → ADK Report Agent → Gemini summary → Report template → PDF export.",
      livePreview:
        "Report preview with risk heatmap, key metrics, and auto-generated executive summary.",
      expectedOutput:
        "PDF report with findings, risk score, recommendations, and stakeholder summary.",
      technologyUsed: ["Google ADK", "Gemini 2.5", "React PDF", "FastAPI", "PostgreSQL"],
      businessValue: [
        "Automates 90% of report writing effort",
        "Consistent, auditable documentation",
        "Accelerates decision-making with AI summaries",
      ],
    },
  },
  {
    step: 7,
    icon: Zap,
    title: "PREDICTIVE MAINTENANCE",
    shortDescription:
      "ML models forecast remaining useful life and failure probability, recommending maintenance actions before failures occur.",
    status: "complete",
    details: ["Remaining Useful Life", "Failure Probability", "Maintenance Recommendation"],
    modal: {
      overview:
        "The Prediction Agent uses ML models to forecast remaining useful life (RUL), failure probability, and generates prioritized maintenance recommendations for each asset component.",
      architecture:
        "Twin data → Prediction Agent → ML models → RUL engine → Maintenance scheduler.",
      livePreview:
        "RUL countdown timers and failure probability curves for each component.",
      expectedOutput:
        "Maintenance plan with prioritized actions and 90-day RUL forecasts.",
      technologyUsed: ["Google ADK", "Vertex AI", "Scikit-learn", "TensorFlow", "FastAPI"],
      businessValue: [
        "Prevents costly unplanned downtime",
        "Extends asset lifespan by 25%",
        "Optimizes maintenance budget allocation",
      ],
    },
  },
  {
    step: 8,
    icon: Bell,
    title: "ALERTS",
    shortDescription:
      "Automated alerts for critical failures, warnings, and informational notifications with full timeline tracking.",
    status: "active",
    details: ["Critical", "Warning", "Info", "Notification Timeline"],
    modal: {
      overview:
        "The Alert Agent monitors all analysis results and prediction outputs in real-time, generating prioritized alerts for critical failures, warnings, and informational updates.",
      architecture:
        "Prediction engine → Alert Agent → Notification rules → Multi-channel dispatch → Timeline log.",
      livePreview:
        "Live notification feed with severity filtering and acknowledgment tracking.",
      expectedOutput:
        "Real-time alerts delivered via email, SMS, Slack, and in-app notifications.",
      technologyUsed: ["Google ADK", "Redis Streams", "WebSocket", "SendGrid", "Slack webhook"],
      businessValue: [
        "0-second mean time to awareness for critical issues",
        "Reduces incident response time by 80%",
        "Full audit trail of all notifications",
      ],
    },
  },
  {
    step: 9,
    icon: Users,
    title: "TEAM COLLABORATION",
    shortDescription:
      "Cross-functional teams — operations, inspection, maintenance, management — collaborate with role-based access control.",
    status: "ready",
    details: ["Operations", "Inspection", "Maintenance", "Management", "Role-Based Access"],
    modal: {
      overview:
        "AeroTwin AI enables seamless collaboration across operations, inspection, maintenance, and management teams with role-based access control and shared workspaces.",
      architecture:
        "Auth service → RBAC engine → Team workspace → Shared findings → Task assignments.",
      livePreview:
        "Team member avatars with role badges and real-time comment threads.",
      expectedOutput:
        "Collaborative workspace with assigned tasks and progress tracking.",
      technologyUsed: ["Next.js", "Clerk Auth", "PostgreSQL", "WebSocket", "Google ADK"],
      businessValue: [
        "Breaks down silos between teams",
        "Centralized communication reduces email by 70%",
        "Clear accountability with task assignments",
      ],
    },
  },
  {
    step: 10,
    icon: ClipboardCheck,
    title: "WORK ORDER & COMPLETION",
    shortDescription:
      "Create work orders, assign engineers, track progress, verify repairs, and close cases with digital twin updates.",
    status: "ready",
    details: ["Create Work Order", "Assign Engineer", "Track Progress", "Verify Repair", "Update Digital Twin", "Close Case"],
    modal: {
      overview:
        "The Work Order Agent converts maintenance recommendations into actionable work orders, assigns them to engineers, and tracks completion with proof-of-repair verification.",
      architecture:
        "Maintenance plan → Work Order Agent → Task assignment → Progress tracking → Digital twin update → Case closure.",
      livePreview:
        "Work order tracker with status badges, assigned engineer, and completion checklist.",
      expectedOutput:
        "Completed work order with repair verification and digital twin updated.",
      technologyUsed: ["Google ADK", "Next.js", "PostgreSQL", "FastAPI", "WebSocket"],
      businessValue: [
        "Closes the loop from detection to resolution",
        "Maintains auditable repair history",
        "Ensures no recommendation is left unaddressed",
      ],
    },
  },
];

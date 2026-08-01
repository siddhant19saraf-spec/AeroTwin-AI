import { DemoAgents } from "@/components/demo/demo-agents";
import { DemoArchitecture } from "@/components/demo/demo-architecture";
import { DemoDrone } from "@/components/demo/demo-drone";
import { DemoFooter } from "@/components/demo/demo-footer";
import { DemoHero } from "@/components/demo/demo-hero";
import { DemoMedia } from "@/components/demo/demo-media";
import { DemoMission } from "@/components/demo/demo-mission";
import { DemoNavbar } from "@/components/demo/demo-navbar";
import { DemoPredictive } from "@/components/demo/demo-predictive";
import { DemoStack } from "@/components/demo/demo-stack";
import { DemoStatus } from "@/components/demo/demo-status";
import { DemoTelemetry } from "@/components/demo/demo-telemetry";
import { DemoTour } from "@/components/demo/demo-tour";
import { DemoTwin } from "@/components/demo/demo-twin";
import { DemoWorkflow } from "@/components/demo/demo-workflow";

export const metadata = {
  title: "AeroTwin AI — Demo Experience Center",
  description:
    "Experience the complete AI-powered drone inspection platform — autonomous missions, Google ADK agents, digital twins, and predictive maintenance.",
};

export default function DemoPage() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <DemoNavbar />
      <main>
        <DemoHero />
        <div className="h-px w-full bg-gradient-to-r from-transparent via-border to-transparent" />
        <DemoStatus />
        <DemoWorkflow />
        <DemoTour />
        <DemoDrone />
        <DemoMission />
        <DemoAgents />
        <DemoTelemetry />
        <DemoTwin />
        <DemoPredictive />
        <DemoArchitecture />
        <DemoStack />
        <DemoMedia />
      </main>
      <DemoFooter />
    </div>
  );
}

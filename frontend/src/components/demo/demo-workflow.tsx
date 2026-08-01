"use client";

import { motion, useInView } from "framer-motion";
import { ChevronDown } from "lucide-react";
import { useRef, useState } from "react";

import { DemoSection } from "@/components/demo/demo-section";
import { workflowSteps } from "@/components/demo/demo-workflow-data";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

const statusConfig = {
  ready: { label: "Ready", color: "bg-muted/20 text-muted-foreground", dot: "bg-border" },
  active: { label: "Active", color: "bg-primary/10 text-primary", dot: "bg-primary" },
  complete: { label: "Complete", color: "bg-success/10 text-success", dot: "bg-success" },
} as const;

function WorkflowCard({ step, isActive, onClick }: {
  step: typeof workflowSteps[number];
  isActive: boolean;
  onClick: () => void;
}) {
  const [isExpanded, setIsExpanded] = useState(false);

  const status = statusConfig[step.status];

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      className="group"
    >
      <Card
        className={cn(
          "relative cursor-pointer border-2 transition-all duration-300 hover:shadow-google-hover",
          isActive ? "border-primary/30" : "border-border hover:border-primary/20",
          isExpanded && "col-span-2",
        )}
        onClick={() => {
          setIsExpanded(!isExpanded);
          onClick();
        }}
      >
        <motion.div
          className="p-6 transition-all"
          whileHover={{ y: -2 }}
        >
          <div className="mb-3 flex items-start justify-between">
            <div className="flex items-center gap-3">
              <motion.div
                className={cn(
                  "flex size-10 shrink-0 items-center justify-center rounded-xl",
                  isActive
                    ? "bg-primary/10 text-primary"
                    : "bg-muted/10 text-muted-foreground",
                )}
                whileHover={{ rotate: 360 }}
                transition={{ duration: 0.6 }}
              >
                <step.icon className="size-5" />
              </motion.div>
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
                  {step.title}
                </h3>
                <p className="mt-1 text-sm text-muted-foreground">{step.shortDescription}</p>
              </div>
            </div>
            <Badge className={cn("text-xs font-medium", status.color)} variant="secondary">
              {status.label}
            </Badge>
          </div>

          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={isExpanded ? { height: "auto", opacity: 1 } : { height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
            className="overflow-hidden"
          >
            <ul className="mb-3 space-y-1.5">
              {step.details.map((detail, i) => (
                <motion.li
                  key={detail}
                  className="flex items-center gap-2 text-sm text-foreground/80"
                  initial={{ opacity: 0, x: -10 }}
                  animate={isExpanded ? { opacity: 1, x: 0 } : { opacity: 0, x: -10 }}
                  transition={{ duration: 0.2, delay: i * 0.05 }}
                >
                  <ChevronDown className="size-3" />
                  {detail}
                </motion.li>
              ))}
            </ul>
            {step.buttonLabel && (
              <Button size="sm" variant="outline" className="mt-2 h-8 text-xs">
                {step.buttonLabel}
              </Button>
            )}
          </motion.div>

          <motion.div
            className="mt-3 flex items-center justify-between"
            initial={{ opacity: 1 }}
            animate={isExpanded ? { opacity: 0 } : { opacity: 1 }}
          >
            <Badge className={cn("text-xs", status.color)} variant="secondary">
              {step.details.length} items
            </Badge>
            <kbd className="text-xs text-muted-foreground/50">Click to expand</kbd>
          </motion.div>
        </motion.div>
      </Card>
    </motion.div>
  );
}

function WorkflowModal({ step }: { step: typeof workflowSteps[number] }) {
  return (
    <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
      <DialogHeader>
        <DialogTitle className="flex items-center gap-3">
          <div className="flex size-10 items-center justify-center rounded-xl bg-primary/10 text-primary">
            <step.icon className="size-5" />
          </div>
          <span className="text-2xl font-bold">{step.title}</span>
        </DialogTitle>
        <DialogDescription className="text-left">
          {step.shortDescription}
        </DialogDescription>
      </DialogHeader>

      <div className="mt-6 space-y-6">
        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Overview
          </h4>
          <p className="text-sm leading-relaxed text-foreground/90">
            {step.modal.overview}
          </p>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Architecture
          </h4>
          <p className="font-mono text-sm text-muted-foreground">
            {step.modal.architecture}
          </p>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Live Preview
          </h4>
          <div className="rounded-xl border border-border bg-muted/5 p-4 text-sm">
            {step.modal.livePreview}
          </div>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Expected Output
          </h4>
          <p className="text-sm text-foreground/80">{step.modal.expectedOutput}</p>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Technology Used
          </h4>
          <div className="flex flex-wrap gap-2">
            {step.modal.technologyUsed.map((tech) => (
              <Badge key={tech} variant="outline" className="text-xs">
                {tech}
              </Badge>
            ))}
          </div>
        </div>

        <div className="space-y-3">
          <h4 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Business Value
          </h4>
          <ul className="space-y-1.5">
            {step.modal.businessValue.map((value, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-foreground/80">
                <span className="text-primary">▸</span>
                {value}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </DialogContent>
  );
}

export function DemoWorkflow() {
  const [activeStep, setActiveStep] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const inView = useInView(containerRef, { once: true, margin: "-100px" });

  const handleStepClick = (stepId: string) => {
    setActiveStep(stepId === activeStep ? null : stepId);
  };

  return (
    <DemoSection id="workflow" className="bg-background">
      <div className="text-center">
        <motion.span
          className="mb-3 inline-flex items-center gap-1.5 rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-primary"
          initial={{ opacity: 0, y: 10 }}
          animate={inView ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
        >
          🚁 How AeroTwin AI Works
        </motion.span>
        <motion.h2
          className="text-3xl font-bold tracking-tight text-foreground md:text-4xl"
          initial={{ opacity: 0, y: 10 }}
          animate={inView ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
          transition={{ delay: 0.1 }}
        >
          From Mission Planning to Actionable Infrastructure Intelligence
        </motion.h2>
        <motion.p
          className="mx-auto mt-3 max-w-2xl text-sm text-muted-foreground md:text-base"
          initial={{ opacity: 0, y: 10 }}
          animate={inView ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
          transition={{ delay: 0.2 }}
        >
          Follow the complete AI-powered drone inspection lifecycle, from planning autonomous
          missions to generating maintenance recommendations and work orders.
        </motion.p>
      </div>

      <div
        ref={containerRef}
        className="relative mt-16 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5"
      >
        {workflowSteps.map((step, index) => (
          <motion.div
            key={step.step}
            initial={{ opacity: 0, y: 20 }}
            animate={inView ? { opacity: 1, y: 0 } : { opacity: 0, y: 20 }}
            transition={{ duration: 0.5, delay: index * 0.08 }}
            className="relative"
          >
            {index < workflowSteps.length - 1 && (
              <motion.div
                className="absolute top-6 left-1/2 hidden h-px w-full -translate-y-1/2 bg-border/50 md:block xl:left-full xl:top-6 xl:h-full xl:w-px xl:-translate-x-1/2 xl:translate-y-0"
                initial={{ scaleX: 0 }}
                animate={inView ? { scaleX: 1 } : { scaleX: 0 }}
                transition={{ duration: 0.6, delay: index * 0.1 + 0.3 }}
              />
            )}

            <Dialog>
              <DialogTrigger asChild>
                <WorkflowCard
                  step={step}
                  isActive={activeStep === String(step.step)}
                  onClick={() => handleStepClick(String(step.step))}
                />
              </DialogTrigger>
              <WorkflowModal step={step} />
            </Dialog>
          </motion.div>
        ))}
      </div>
    </DemoSection>
  );
}

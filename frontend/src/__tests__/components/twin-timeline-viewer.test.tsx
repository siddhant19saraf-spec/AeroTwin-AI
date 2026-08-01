import { render, screen } from "@testing-library/react";

import { TimelineViewer } from "@/components/twin/timeline-viewer";

const sampleEntries = [
  {
    id: "1",
    event_type: "inspection_completed",
    timestamp: "2026-07-26T10:00:00Z",
    description: "Routine inspection completed",
    severity: "good",
    actor: "drone-1",
    details: null,
    version: 3,
  },
  {
    id: "2",
    event_type: "defect_detected",
    timestamp: "2026-07-26T11:00:00Z",
    description: "Crack detected on structural member",
    severity: "critical",
    actor: "vision-ai",
    details: null,
    version: null,
  },
];

describe("TimelineViewer", () => {
  it("renders timeline entries", () => {
    render(<TimelineViewer entries={sampleEntries} total={2} />);
    expect(screen.getByText("Routine inspection completed")).toBeInTheDocument();
    expect(screen.getByText("Crack detected on structural member")).toBeInTheDocument();
  });

  it("shows empty state", () => {
    render(<TimelineViewer entries={[]} total={0} />);
    expect(screen.getByText("No timeline events yet")).toBeInTheDocument();
  });

  it("shows total count", () => {
    render(<TimelineViewer entries={sampleEntries} total={5} />);
    expect(screen.getByText("5 events recorded")).toBeInTheDocument();
  });

  it("shows load more button when there are more", () => {
    render(<TimelineViewer entries={sampleEntries} total={10} />);
    expect(screen.getByText(/Show more/)).toBeInTheDocument();
  });

  it("hides load more when all shown", () => {
    render(<TimelineViewer entries={sampleEntries} total={2} />);
    expect(screen.queryByText(/Show more/)).not.toBeInTheDocument();
  });
});

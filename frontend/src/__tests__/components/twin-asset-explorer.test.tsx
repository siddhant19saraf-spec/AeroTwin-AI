import { render, screen } from "@testing-library/react";

import { AssetExplorer } from "@/components/twin/asset-explorer";

describe("AssetExplorer", () => {
  it("renders tower assets", () => {
    render(<AssetExplorer />);
    expect(screen.getByText("Tower Structure")).toBeInTheDocument();
  });

  it("renders with custom assets", () => {
    const assets = [
      { id: "custom", name: "Custom Asset", type: "tower", status: "active" },
    ];
    render(<AssetExplorer assets={assets} />);
    expect(screen.getByText("Custom Asset")).toBeInTheDocument();
  });

  it("renders status badges", () => {
    render(<AssetExplorer />);
    expect(screen.getAllByText("active").length).toBeGreaterThan(0);
    expect(screen.getByText("degraded")).toBeInTheDocument();
  });
});

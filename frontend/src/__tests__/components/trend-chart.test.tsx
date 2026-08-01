import { render, screen } from '@testing-library/react';

import { TrendChart } from '@/components/charts/trend-chart';

describe('TrendChart', () => {
  const data = [
    { label: '2026-01', value: 10 },
    { label: '2026-02', value: 20 },
    { label: '2026-03', value: 15 },
  ];

  it('renders chart with data points', () => {
    const { container } = render(<TrendChart data={data} />);
    expect(container.querySelector('svg')).toBeInTheDocument();
  });

  it('renders x-axis labels', () => {
    render(<TrendChart data={data} />);
    expect(screen.getByText('2026-01')).toBeInTheDocument();
    expect(screen.getByText('2026-03')).toBeInTheDocument();
  });

  it('renders empty state when no data', () => {
    render(<TrendChart data={[]} />);
    expect(screen.getByText('No trend data available')).toBeInTheDocument();
  });
});

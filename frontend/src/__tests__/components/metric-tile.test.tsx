import { render, screen } from '@testing-library/react';

import { MetricTile } from '@/components/shared/metric-tile';

describe('MetricTile', () => {
  it('renders label and value', () => {
    render(<MetricTile label="Uptime" value="99.9%" />);
    expect(screen.getByText('Uptime')).toBeInTheDocument();
    expect(screen.getByText('99.9%')).toBeInTheDocument();
  });

  it('renders change indicator', () => {
    render(<MetricTile label="Errors" value="5" trend={-2} />);
    expect(screen.getByText('2%')).toBeInTheDocument();
  });
});

import { render, screen } from '@testing-library/react';

import { HealthGauge } from '@/components/charts/health-gauge';

describe('HealthGauge', () => {
  it('renders with health score', () => {
    render(<HealthGauge value={85} label="Tower Health" />);
    expect(screen.getByText('85%')).toBeInTheDocument();
  });

  it('renders with label', () => {
    render(<HealthGauge value={75} label="Tower Health" />);
    expect(screen.getByText('Tower Health')).toBeInTheDocument();
  });
});

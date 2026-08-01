import { render, screen, act } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

import { KpiCard } from '@/components/charts/kpi-card';

describe('KpiCard', () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders title and value', () => {
    vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] });
    render(<KpiCard title="Total Towers" value="42" icon={<span>icon</span>} />);
    expect(screen.getByText('Total Towers')).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(1000);
    });
    expect(screen.getByText('42')).toBeInTheDocument();
  });

  it('renders trend indicator', () => {
    render(
      <KpiCard
        title="Defects"
        value="10"
        icon={<span>icon</span>}
        trend={{ value: 5, label: 'vs last month', isUp: false }}
      />,
    );
    expect(screen.getByText('5%')).toBeInTheDocument();
    expect(screen.getByText('vs last month')).toBeInTheDocument();
  });

  it('renders icon when provided', () => {
    render(<KpiCard title="Health" value="95" icon={<span>icon</span>} />);
    expect(screen.getByText('icon')).toBeInTheDocument();
  });
});

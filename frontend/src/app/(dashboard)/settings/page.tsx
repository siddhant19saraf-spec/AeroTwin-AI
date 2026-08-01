"use client";

import {
  User,
  Palette,
  Bell,
  Key,
  Users,
  CreditCard,
  Eye,
  EyeOff,
  Copy,
  Trash2,
  Moon,
  Sun,
  Monitor,
  Upload,
  Check,
  Save,
} from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { PageHeader } from "@/components/shared/page-header";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";

type SettingsTab = "profile" | "appearance" | "notifications" | "api-keys" | "team" | "billing";

const tabs: { key: SettingsTab; label: string; icon: React.ReactNode }[] = [
  { key: "profile", label: "Profile", icon: <User className="h-4 w-4" /> },
  { key: "appearance", label: "Appearance", icon: <Palette className="h-4 w-4" /> },
  { key: "notifications", label: "Notifications", icon: <Bell className="h-4 w-4" /> },
  { key: "api-keys", label: "API Keys", icon: <Key className="h-4 w-4" /> },
  { key: "team", label: "Team", icon: <Users className="h-4 w-4" /> },
  { key: "billing", label: "Billing", icon: <CreditCard className="h-4 w-4" /> },
];

interface ApiKey {
  id: string;
  name: string;
  key: string;
  created: string;
  lastUsed: string;
}

const mockApiKeys: ApiKey[] = [
  { id: "ak1", name: "Production API Key", key: "at_live_8a7f3b2c1d9e4f5a6b7c8d9e0f1a2b3c", created: "2026-01-15", lastUsed: "2026-07-25" },
  { id: "ak2", name: "Staging API Key", key: "at_test_1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6", created: "2026-03-20", lastUsed: "2026-07-24" },
  { id: "ak3", name: "Development Key", key: "at_dev_9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4", created: "2026-05-10", lastUsed: "2026-07-23" },
  { id: "ak4", name: "CI/CD Pipeline Key", key: "at_ci_0f1e2d3c4b5a6d7e8f9a0b1c2d3e4f5", created: "2026-04-01", lastUsed: "2026-07-22" },
  { id: "ak5", name: "Partner Integration Key", key: "at_partner_5a4b3c2d1e0f9a8b7c6d5e4f3a2b1c", created: "2026-02-14", lastUsed: "2026-07-20" },
];

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<SettingsTab>("profile");
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [theme, setTheme] = useState<string>("system");
  const [fontSize, setFontSize] = useState<string>("medium");
  const [reducedMotion, setReducedMotion] = useState(false);
  const [saving, setSaving] = useState(false);
  const [profile, setProfile] = useState({
    name: "Alex Drake",
    email: "alex.drake@aerotwin.ai",
    region: "North America",
  });
  const [notificationToggles, setNotificationToggles] = useState({
    mission_complete: true,
    defect_found: true,
    report_ready: true,
    prediction_alert: true,
    compliance_violation: true,
    system_alert: true,
    invitation: false,
  });

  const toggleKeyVisibility = (id: string) => {
    setVisibleKeys((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleCopy = async (key: string) => {
    await navigator.clipboard.writeText(key);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 2000);
  };

  const maskKey = (k: string) => {
    if (k.length <= 12) return k;
    return k.slice(0, 8) + "••••••••" + k.slice(-4);
  };

  const handleSaveProfile = async () => {
    if (!profile.name.trim() || !profile.email.trim()) {
      toast.error("Name and email are required");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profile.email)) {
      toast.error("Please enter a valid email address");
      return;
    }
    setSaving(true);
    try {
      await new Promise((r) => setTimeout(r, 400));
      toast.success("Profile updated successfully");
    } catch {
      toast.error("Failed to save profile");
    } finally {
      setSaving(false);
    }
  };

  const handleReset = () => {
    setProfile({ name: "Alex Drake", email: "alex.drake@aerotwin.ai", region: "North America" });
    setTheme("system");
    setFontSize("medium");
    setReducedMotion(false);
  };

  const renderProfile = () => (
    <div className="space-y-6">
      <div>
        <h3 className="section-title">Profile Information</h3>
        <p className="text-sm text-muted-foreground">Manage your personal information and account settings.</p>
      </div>

      <div className="flex items-center gap-4">
        <Avatar className="h-16 w-16">
          <AvatarFallback className="text-lg font-semibold">AD</AvatarFallback>
        </Avatar>
        <div>
          <Button variant="outline" size="sm">
            <Upload className="mr-2 h-4 w-4" />
            Upload Avatar
          </Button>
          <p className="mt-1 text-xs text-muted-foreground">PNG, JPG up to 2MB</p>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <label className="text-sm font-medium">Full Name</label>
          <Input
            value={profile.name}
            onChange={(e) => setProfile({ ...profile, name: e.target.value })}
            placeholder="Full Name"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Email</label>
          <Input
            type="email"
            value={profile.email}
            onChange={(e) => setProfile({ ...profile, email: e.target.value })}
            placeholder="you@example.com"
          />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Role</label>
          <Input defaultValue="Senior Engineer" readOnly className="bg-muted/50" />
        </div>
        <div className="space-y-2">
          <label className="text-sm font-medium">Region</label>
          <Input
            value={profile.region}
            onChange={(e) => setProfile({ ...profile, region: e.target.value })}
            placeholder="Region"
          />
        </div>
      </div>

      <div className="flex gap-2">
        <Button onClick={handleSaveProfile} disabled={saving}>
          {saving ? "Saving..." : "Save Changes"}
          <Save className="ml-2 h-4 w-4" />
        </Button>
        <Button variant="outline" onClick={handleReset}>
          Cancel
        </Button>
      </div>
    </div>
  );

  const renderAppearance = () => (
    <div className="space-y-6">
      <div>
        <h3 className="section-title">Appearance</h3>
        <p className="text-sm text-muted-foreground">Customize the look and feel of the application.</p>
      </div>

      <div className="space-y-3">
        <p className="text-sm font-medium">Theme</p>
        <div className="flex gap-3">
          {[
            { value: "light", label: "Light", icon: <Sun className="h-4 w-4" /> },
            { value: "dark", label: "Dark", icon: <Moon className="h-4 w-4" /> },
            { value: "system", label: "System", icon: <Monitor className="h-4 w-4" /> },
          ].map((option) => (
            <button
              key={option.value}
              onClick={() => setTheme(option.value)}
              className={cn(
                "flex items-center gap-2 rounded-lg border px-4 py-3 text-sm font-medium transition-colors",
                theme === option.value
                  ? "border-primary bg-primary/5 text-primary"
                  : "border-input hover:border-muted-foreground",
              )}
            >
              {option.icon}
              {option.label}
            </button>
          ))}
        </div>
      </div>

      <Separator />

      <div className="space-y-3">
        <p className="text-sm font-medium">Font Size</p>
        <select
          className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm"
          value={fontSize}
          onChange={(e) => setFontSize(e.target.value)}
        >
          <option value="small">Small</option>
          <option value="medium">Medium</option>
          <option value="large">Large</option>
        </select>
      </div>

      <Separator />

      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium">Reduced Motion</p>
          <p className="text-xs text-muted-foreground">Minimize animations and transitions</p>
        </div>
        <button
          onClick={() => setReducedMotion(!reducedMotion)}
          className={cn(
            "relative h-6 w-11 rounded-full transition-colors",
            reducedMotion ? "bg-primary" : "bg-muted",
          )}
        >
          <span className={cn(
            "absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white transition-transform shadow-sm",
            reducedMotion && "translate-x-5",
          )} />
        </button>
      </div>
    </div>
  );

  const renderNotificationsTab = () => (
    <div className="space-y-6">
      <div>
        <h3 className="section-title">Notification Preferences</h3>
        <p className="text-sm text-muted-foreground">Choose which notifications you want to receive.</p>
      </div>

      <div className="space-y-4">
        {[
          { key: "mission_complete" as const, label: "Mission Complete", desc: "When an inspection mission completes" },
          { key: "defect_found" as const, label: "Defect Found", desc: "When a critical defect is detected" },
          { key: "report_ready" as const, label: "Report Ready", desc: "When a new report is generated" },
          { key: "prediction_alert" as const, label: "Prediction Alert", desc: "When maintenance predictions trigger alerts" },
          { key: "compliance_violation" as const, label: "Compliance Violation", desc: "When compliance issues are detected" },
          { key: "system_alert" as const, label: "System Alert", desc: "When system health issues arise" },
          { key: "invitation" as const, label: "Invitations", desc: "When you are invited to teams or reviews" },
        ].map((item) => (
          <div key={item.key} className="flex items-center justify-between rounded-lg border p-4">
            <div>
              <p className="text-sm font-medium">{item.label}</p>
              <p className="text-xs text-muted-foreground">{item.desc}</p>
            </div>
            <button
              onClick={() => setNotificationToggles((prev) => ({ ...prev, [item.key]: !prev[item.key] }))}
              className={cn(
                "relative h-6 w-11 rounded-full transition-colors",
                notificationToggles[item.key] ? "bg-primary" : "bg-muted",
              )}
            >
              <span className={cn(
                "absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white transition-transform shadow-sm",
                notificationToggles[item.key] && "translate-x-5",
              )} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );

  const renderApiKeys = () => (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="section-title">API Keys</h3>
          <p className="text-sm text-muted-foreground">Manage API keys for programmatic access.</p>
        </div>
        <Button size="sm">Generate New Key</Button>
      </div>

      <div className="space-y-3">
        {mockApiKeys.map((apiKey) => (
          <div key={apiKey.id} className="glass-card p-4">
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium">{apiKey.name}</p>
                <div className="mt-1 flex items-center gap-2">
                  <code className="rounded bg-muted/50 px-2 py-1 text-xs font-mono">
                    {visibleKeys.has(apiKey.id) ? apiKey.key : maskKey(apiKey.key)}
                  </code>
                  <button
                    onClick={() => toggleKeyVisibility(apiKey.id)}
                    className="text-muted-foreground hover:text-foreground"
                  >
                    {visibleKeys.has(apiKey.id) ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                  </button>
                </div>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Created {apiKey.created} · Last used {apiKey.lastUsed}
                </p>
              </div>
              <div className="flex items-center gap-1 shrink-0">
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => handleCopy(apiKey.key)}
                >
                  {copiedKey === apiKey.key ? <Check className="h-3.5 w-3.5 text-success" /> : <Copy className="h-3.5 w-3.5" />}
                </Button>
                <Button variant="ghost" size="icon" className="h-8 w-8 text-destructive hover:text-destructive">
                  <Trash2 className="h-3.5 w-3.5" />
                </Button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  const renderTeam = () => (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="section-title">Team Members</h3>
          <p className="text-sm text-muted-foreground">Manage your team and their permissions.</p>
        </div>
        <Button size="sm">Invite Member</Button>
      </div>
      <div className="space-y-2">
        {[
          { name: "Alex Drake", email: "alex@aerotwin.ai", role: "Admin" },
          { name: "Sarah Chen", email: "sarah@aerotwin.ai", role: "Engineer" },
          { name: "Marcus Johnson", email: "marcus@aerotwin.ai", role: "Pilot" },
          { name: "Elena Rodriguez", email: "elena@aerotwin.ai", role: "Viewer" },
        ].map((member) => (
          <div key={member.email} className="flex items-center justify-between rounded-lg border p-3">
            <div className="flex items-center gap-3">
              <Avatar className="h-9 w-9">
                <AvatarFallback className="text-xs font-semibold">{member.name.split(" ").map((n) => n[0]).join("")}</AvatarFallback>
              </Avatar>
              <div>
                <p className="text-sm font-medium">{member.name}</p>
                <p className="text-xs text-muted-foreground">{member.email}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-muted px-2.5 py-0.5 text-[10px] font-medium text-muted-foreground">{member.role}</span>
              <Button variant="ghost" size="sm" className="text-xs">Manage</Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  const renderBilling = () => (
    <div className="space-y-6">
      <div>
        <h3 className="section-title">Billing & Subscription</h3>
        <p className="text-sm text-muted-foreground">Manage your subscription plan and payment methods.</p>
      </div>

      <div className="glass-card p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-lg font-semibold">Enterprise Plan</p>
            <p className="text-sm text-muted-foreground">$2,499/month · Annual billing</p>
          </div>
          <span className="rounded-full bg-success/10 px-3 py-1 text-xs font-medium text-success">Active</span>
        </div>
        <Separator className="my-4" />
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Towers</span>
            <span className="font-medium">Unlimited</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Users</span>
            <span className="font-medium">25 included</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">API Calls</span>
            <span className="font-medium">500K / month</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Storage</span>
            <span className="font-medium">1 TB</span>
          </div>
        </div>
        <div className="mt-4 flex gap-2">
          <Button variant="outline" size="sm">Change Plan</Button>
          <Button variant="outline" size="sm">View Invoices</Button>
        </div>
      </div>
    </div>
  );

  const contentMap: Record<SettingsTab, React.ReactNode> = {
    profile: renderProfile(),
    appearance: renderAppearance(),
    notifications: renderNotificationsTab(),
    "api-keys": renderApiKeys(),
    team: renderTeam(),
    billing: renderBilling(),
  };

  return (
    <div className="page-container space-y-6 p-6">
      <PageHeader title="Settings" description="Manage your account and application preferences." />

      <div className="flex flex-col gap-6 lg:flex-row">
        <aside className="lg:w-56 shrink-0">
          <nav className="glass-card flex flex-col gap-1 p-2 lg:sticky lg:top-6">
            {tabs.map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  activeTab === tab.key
                    ? "bg-primary text-primary-foreground"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </nav>
        </aside>

        <div className="flex-1 min-w-0">
          <div className="glass-card p-6">
            {contentMap[activeTab]}
          </div>
        </div>
      </div>
    </div>
  );
}

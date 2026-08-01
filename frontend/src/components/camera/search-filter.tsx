"use client";

import { Search, Filter, X } from "lucide-react";
import * as React from "react";

import { Card, CardContent } from "@/components/shared/card";
import { Input } from "@/components/ui/input";

interface SearchFilterProps {
  search: string;
  onSearchChange: (value: string) => void;
  mediaType: string;
  onMediaTypeChange: (value: string) => void;
}

export function SearchFilter({ search, onSearchChange, mediaType, onMediaTypeChange }: SearchFilterProps) {
  return (
    <Card>
      <CardContent className="p-3">
        <div className="flex items-center gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Search media..."
              value={search}
              onChange={(e) => onSearchChange(e.target.value)}
              className="h-8 pl-8 text-xs"
            />
            {search && (
              <button
                onClick={() => onSearchChange("")}
                className="absolute right-2 top-1/2 -translate-y-1/2"
              >
                <X className="h-3 w-3 text-muted-foreground" />
              </button>
            )}
          </div>
          <div className="flex items-center gap-1">
            <Filter className="h-3.5 w-3.5 text-muted-foreground" />
            <select
              value={mediaType}
              onChange={(e) => onMediaTypeChange(e.target.value)}
              className="h-8 rounded-md border border-border/30 bg-background px-2 text-xs"
            >
              <option value="">All</option>
              <option value="image">Images</option>
              <option value="video">Videos</option>
            </select>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

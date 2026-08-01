"""Tests for the Google ADK Vision Agent tools."""

import pytest

from app.vision.agent import vision_agent_tools


class TestVisionAgentTool:
    def test_tool_instance(self):
        assert vision_agent_tools is not None
        assert hasattr(vision_agent_tools, "inspect_image")
        assert hasattr(vision_agent_tools, "get_defect_summary")
        assert hasattr(vision_agent_tools, "get_maintenance_recommendations")
        assert hasattr(vision_agent_tools, "get_digital_twin_update")

    @pytest.mark.asyncio
    async def test_get_defect_summary_not_found(self):
        result = await vision_agent_tools.get_defect_summary("nonexistent")
        assert result["found"] is False

    @pytest.mark.asyncio
    async def test_get_maintenance_recommendations_not_found(self):
        result = await vision_agent_tools.get_maintenance_recommendations("nonexistent")
        assert result == []

    @pytest.mark.asyncio
    async def test_get_digital_twin_update_not_found(self):
        result = await vision_agent_tools.get_digital_twin_update("nonexistent")
        assert result["updated"] is False

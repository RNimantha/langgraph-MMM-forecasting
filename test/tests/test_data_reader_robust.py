"""Tests for robust MMM data reader functionality."""
import os
import tempfile
from pathlib import Path

import pandas as pd
import pytest

from MM_model.data_reader import load_and_prepare, suggest_mapping, _clean_numeric_string, _infer_frequency
from app.util.errors import ValidationError


def create_test_csv(content: str) -> str:
    """Helper to create a temporary CSV file."""
    fd, path = tempfile.mkstemp(suffix='.csv')
    with os.fdopen(fd, 'w') as f:
        f.write(content)
    return path


class TestRobustDataReader:
    """Test robust data preparation features."""
    
    def test_handles_unnamed_index_column(self):
        """Test that unnamed index columns are automatically dropped."""
        csv_content = """,date,kpi,channel1_spend
0,2023-01-01,100,50
1,2023-01-02,110,55
2,2023-01-03,120,60"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should have dropped the unnamed column
            assert "" not in result.df.columns
            assert "Unnamed: 0" not in result.df.columns
            assert len(result.meta["warnings"]) > 0
            assert any("unnamed" in w.lower() for w in result.meta["warnings"])
            
        finally:
            os.unlink(csv_path)
    
    def test_impressions_clicks_null_doesnt_crash(self):
        """Test that null impressions/clicks don't cause crashes."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,50
2023-01-02,110,55
2023-01-03,120,60"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {
                    "channel1": {
                        "spend": "channel1_spend",
                        "impressions": None,  # Null
                        "clicks": None  # Null
                    }
                }
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should succeed without impressions/clicks
            assert len(result.df) == 3
            assert "channel1_spend" in result.df.columns
            assert "channel1_impressions" not in result.df.columns
            assert "channel1_clicks" not in result.df.columns
            
        finally:
            os.unlink(csv_path)
    
    def test_non_numeric_spend_parses_correctly(self):
        """Test that non-numeric spend values like '1,234.56' parse correctly."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,"1,234.56"
2023-01-02,110,"$2,345.67"
2023-01-03,120,"  3456.78  \""""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should have parsed correctly
            assert len(result.df) == 3
            assert result.df["channel1_spend"].iloc[0] == pytest.approx(1234.56)
            assert result.df["channel1_spend"].iloc[1] == pytest.approx(2345.67)
            assert result.df["channel1_spend"].iloc[2] == pytest.approx(3456.78)
            
        finally:
            os.unlink(csv_path)
    
    def test_missing_optional_control_warning_not_crash(self):
        """Test that missing optional control generates warning, not crash."""
        csv_content = """date,kpi,channel1_spend,control1
2023-01-01,100,50,1.5
2023-01-02,110,55,1.6
2023-01-03,120,60,1.7"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}},
                "controls": ["control1", "control2_missing"]  # control2 doesn't exist
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should succeed with warning
            assert len(result.df) == 3
            assert "control1" in result.df.columns
            assert "control2_missing" not in result.df.columns
            assert any("control2_missing" in w for w in result.meta["warnings"])
            
        finally:
            os.unlink(csv_path)
    
    def test_missing_required_spend_raises_error(self):
        """Test that missing required spend column raises HTTP 400 equivalent."""
        csv_content = """date,kpi
2023-01-01,100
2023-01-02,110"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend_missing"}}
            }
            
            with pytest.raises(ValidationError) as exc_info:
                load_and_prepare(csv_path, mapping)
            
            # Should mention the missing column
            assert "channel1_spend_missing" in str(exc_info.value).lower() or "not found" in str(exc_info.value).lower()
            
        finally:
            os.unlink(csv_path)
    
    def test_strict_channels_mode(self):
        """Test strict_channels option."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,50"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {
                    "channel1": {"spend": "channel1_spend"},
                    "channel2": {"spend": "channel2_missing"}
                },
                "_options": {"strict_channels": True}
            }
            
            with pytest.raises(ValidationError):
                load_and_prepare(csv_path, mapping)
            
        finally:
            os.unlink(csv_path)
    
    def test_non_strict_channels_mode(self):
        """Test non-strict channels mode allows missing channels."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,50
2023-01-02,110,55
2023-01-03,120,60"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {
                    "channel1": {"spend": "channel1_spend"},
                    "channel2": {"spend": "channel2_missing"}
                },
                "_options": {"strict_channels": False}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should succeed with only channel1
            assert len(result.df) == 3
            assert "channel1" in result.meta["channels"]
            assert "channel2" not in result.meta["channels"]
            assert any("channel2" in w for w in result.meta["warnings"])
            
        finally:
            os.unlink(csv_path)
    
    def test_inferred_frequency(self):
        """Test frequency inference."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,50
2023-01-08,110,55
2023-01-15,120,60"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should detect weekly frequency
            assert result.meta["inferred_frequency"] == "weekly"
            
        finally:
            os.unlink(csv_path)
    
    def test_columns_used_and_dropped_tracking(self):
        """Test that columns_used and columns_dropped are tracked."""
        csv_content = """date,kpi,channel1_spend,extra1,extra2
2023-01-01,100,50,1,2
2023-01-02,110,55,3,4
2023-01-03,120,60,5,6"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should track used and dropped columns
            assert "date" in result.meta["columns_used"]
            assert "kpi" in result.meta["columns_used"]
            assert "channel1_spend" in result.meta["columns_used"]
            assert "extra1" in result.meta["columns_dropped"]
            assert "extra2" in result.meta["columns_dropped"]
            
        finally:
            os.unlink(csv_path)
    
    def test_deduplication(self):
        """Test that duplicate rows are removed."""
        csv_content = """date,kpi,channel1_spend
2023-01-01,100,50
2023-01-01,110,55
2023-01-02,120,60"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            mapping = {
                "date": "date",
                "kpi": "kpi",
                "channels": {"channel1": {"spend": "channel1_spend"}}
            }
            
            result = load_and_prepare(csv_path, mapping)
            
            # Should have removed duplicate (kept last)
            assert len(result.df) == 2
            assert any("duplicate" in w.lower() for w in result.meta["warnings"])
            
        finally:
            os.unlink(csv_path)


class TestSuggestMapping:
    """Test auto-mapping suggestion functionality."""
    
    def test_suggest_mapping_basic(self):
        """Test basic mapping suggestion."""
        csv_content = """date,conversions,facebook_spend,google_spend,promo_flag
2023-01-01,100,50,30,1
2023-01-02,110,55,35,0"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            suggestions = suggest_mapping(csv_path)
            
            # Should detect date and kpi
            assert suggestions["date"] == "date"
            assert suggestions["kpi"] == "conversions"
            
            # Should detect channels
            assert "facebook" in suggestions["channels"]
            assert "google" in suggestions["channels"]
            assert suggestions["channels"]["facebook"]["spend"] == "facebook_spend"
            
            # Should detect controls
            assert "promo_flag" in suggestions["controls"]
            
        finally:
            os.unlink(csv_path)
    
    def test_suggest_mapping_with_impressions(self):
        """Test mapping suggestion with impressions and clicks."""
        csv_content = """time,sales,fb_spend,fb_impressions,fb_clicks
2023-01-01,100,50,1000,100
2023-01-02,110,55,1100,110"""
        
        csv_path = create_test_csv(csv_content)
        
        try:
            suggestions = suggest_mapping(csv_path)
            
            # Should detect time as date
            assert suggestions["date"] == "time"
            
            # Should detect sales as kpi
            assert suggestions["kpi"] == "sales"
            
            # Should group fb columns
            assert "fb" in suggestions["channels"]
            assert suggestions["channels"]["fb"]["spend"] == "fb_spend"
            assert suggestions["channels"]["fb"].get("impressions") == "fb_impressions"
            assert suggestions["channels"]["fb"].get("clicks") == "fb_clicks"
            
        finally:
            os.unlink(csv_path)


class TestHelperFunctions:
    """Test helper functions."""
    
    def test_clean_numeric_string(self):
        """Test numeric string cleaning."""
        series = pd.Series(["1,234.56", "$2,345.67", "  3456.78  ", "invalid", ""])
        
        cleaned = _clean_numeric_string(series)
        
        assert cleaned.iloc[0] == pytest.approx(1234.56)
        assert cleaned.iloc[1] == pytest.approx(2345.67)
        assert cleaned.iloc[2] == pytest.approx(3456.78)
        assert pd.isna(cleaned.iloc[3])
        assert pd.isna(cleaned.iloc[4])
    
    def test_infer_frequency_daily(self):
        """Test daily frequency inference."""
        dates = pd.Series(pd.date_range("2023-01-01", periods=10, freq="D"))
        freq = _infer_frequency(dates)
        assert freq == "daily"
    
    def test_infer_frequency_weekly(self):
        """Test weekly frequency inference."""
        dates = pd.Series(pd.date_range("2023-01-01", periods=10, freq="W"))
        freq = _infer_frequency(dates)
        assert freq == "weekly"
    
    def test_infer_frequency_monthly(self):
        """Test monthly frequency inference."""
        dates = pd.Series(pd.date_range("2023-01-01", periods=10, freq="MS"))
        freq = _infer_frequency(dates)
        assert freq == "monthly"

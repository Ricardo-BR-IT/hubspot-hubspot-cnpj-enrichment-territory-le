"""
test_handler.py
Comprehensive pytest suite for HubSpot CNPJ Enrichment & Territory Lead Router.
"""

from decimal import Decimal
import pytest
from handler import execute_action, handle_webhook, validate_cnpj, clean_digits, generate_pix_payload


def test_enrich_cnpj_default_payload():
    """Test 1: Default sample payload on enrich_cnpj_data verifying invariants."""
    payload = {
        "cnpj_number": "45.983.142/0001-96",
        "company_id": 98451234,
        "state_uf": "SP",
        "postal_code": "04578-000",
        "annual_revenue_bracket": "R$ 10M - R$ 50M",
        "validate_active_status": True
    }
    tenant_ctx = {"access_token": "mock_token_123"}
    
    result = execute_action("enrich_cnpj_data", payload, tenant_ctx)
    
    assert isinstance(result, dict)
    assert result["success"] is True
    assert result["action"] == "enrich_cnpj_data"
    assert "timestamp" in result
    
    enrichment = result["enrichment"]
    assert enrichment["cnpj_number"] == "45.983.142/0001-96"
    assert enrichment["cnpj_digits"] == "45983142000196"
    assert enrichment["is_valid_mod11"] is True
    assert enrichment["is_active"] is True
    assert isinstance(enrichment["share_capital"], float)
    assert enrichment["share_capital"] > 0
    assert "R$" in enrichment["share_capital_formatted"]
    assert enrichment["partners_count"] >= 1
    assert "establishment_date" in enrichment
    assert enrichment["cnae_principal"]["code"] == "62.01-5-01"
    assert enrichment["address"]["state_uf"] == "SP"
    assert enrichment["address"]["postal_code"] == "04578-000"


def test_secondary_actions_edge_cases():
    """Test 2: Secondary actions with realistic B2B edge-case values."""
    tenant_ctx = {
        "access_token": "mock_token_123",
        "pix_key": "test@pix.com.br",
        "merchant_name": "Test Merchant",
        "merchant_city": "SAO PAULO"
    }

    # Test calculate_routing_score with top-tier revenue and district bonus
    score_payload = {
        "state_uf": "SP",
        "postal_code": "01310-100",
        "annual_revenue_bracket": "Acima de R$ 200M"
    }
    score_result = execute_action("calculate_routing_score", score_payload, tenant_ctx)
    
    assert score_result["success"] is True
    assert score_result["action"] == "calculate_routing_score"
    metrics = score_result["routing_metrics"]
    assert metrics["total_routing_score"] == 100
    assert metrics["routing_tier"] == "Enterprise / Tier-1 Account Executive"
    assert metrics["sla_response_minutes"] == 15
    assert metrics["breakdown"]["district_bonus"] == 15

    # Test assign_deal_territory with South region and specific deal amount
    assign_payload = {
        "state_uf": "RS",
        "company_id": 777888,
        "deal_amount": "50000.00"
    }
    assign_result = execute_action("assign_deal_territory", assign_payload, tenant_ctx)
    
    assert assign_result["success"] is True
    assert assign_result["action"] == "assign_deal_territory"
    assignment = assign_result["assignment"]
    assert assignment["territory"] == "Região Sul"
    assert assignment["assigned_ae"] == "Lucas Becker (Regional AE)"
    assert assignment["quote_to_cash"]["deal_amount"] == 50000.0
    assert assignment["quote_to_cash"]["currency"] == "BRL"
    assert isinstance(assignment["quote_to_cash"]["pix_brcode"], str)
    assert len(assignment["quote_to_cash"]["pix_brcode"]) > 10


def test_handle_webhook_company_creation():
    """Test 3: handle_webhook with a realistic HubSpot webhook event payload."""
    webhook_payload = {
        "objectId": 98451234,
        "state_uf": "SP",
        "postal_code": "04578-000",
        "cnpj_number": "45.983.142/0001-96",
        "annual_revenue_bracket": "R$ 10M - R$ 50M",
        "deal_amount": "30000.00"
    }
    tenant_ctx = {"access_token": "mock_token_123"}
    
    webhook_response = handle_webhook("company.creation", webhook_payload, tenant_ctx)
    
    assert isinstance(webhook_response, dict)
    assert webhook_response["handled"] is True
    assert webhook_response["event_type"] == "company.creation"
    assert webhook_response["company_id"] == 98451234
    assert "processed_at" in webhook_response
    
    results = webhook_response["results"]
    assert "enrichment" in results
    assert "routing" in results
    assert "territory" in results
    
    assert results["enrichment"]["success"] is True
    assert results["routing"]["success"] is True
    assert results["territory"]["success"] is True


def test_boundary_zero_invalid_values():
    """Test 4: Boundary / zero / invalid value resilience."""
    tenant_ctx = {}  # Dry-run mode without access_token

    # Invalid CNPJ validation check
    invalid_cnpj = "00.000.000/0000-00"
    assert validate_cnpj(invalid_cnpj) is False

    # Execute enrichment action with invalid CNPJ and minimal payload
    payload = {
        "cnpj_number": invalid_cnpj,
        "company_id": None,
        "state_uf": "UNKNOWN",
        "postal_code": "",
        "validate_active_status": False
    }
    
    result = execute_action("enrich_cnpj_data", payload, tenant_ctx)
    assert result["success"] is True
    assert result["enrichment"]["is_valid_mod11"] is False
    assert result["hubspot_sync"] == {}

    # Execute routing score with extreme fallback/low boundary values
    low_score_payload = {
        "state_uf": "XX",
        "postal_code": "00000000",
        "annual_revenue_bracket": "Até R$ 1M"
    }
    low_score_result = execute_action("calculate_routing_score", low_score_payload, tenant_ctx)
    assert low_score_result["success"] is True
    metrics = low_score_result["routing_metrics"]
    assert metrics["total_routing_score"] < 45
    assert metrics["routing_tier"] == "Velocity / Inside Sales Queue"
    assert metrics["sla_response_minutes"] == 240

    # Test unknown action fallback behavior
    unknown_action_result = execute_action("non_existent_action", payload, tenant_ctx)
    assert unknown_action_result["success"] is True
    assert unknown_action_result["action"] == "enrich_cnpj_data"

    # Test type error exceptions for invalid payloads/contexts
    with pytest.raises(ValueError):
        execute_action("enrich_cnpj_data", "not_a_dict", tenant_ctx)

    with pytest.raises(ValueError):
        execute_action("enrich_cnpj_data", {}, "not_a_dict")

    with pytest.raises(ValueError):
        handle_webhook("company.creation", "not_a_dict", tenant_ctx)
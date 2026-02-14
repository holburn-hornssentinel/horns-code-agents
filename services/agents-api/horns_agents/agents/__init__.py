"""Agent registry - maps agent names to classes."""

from horns_agents.agents.security import SecurityAgent
from horns_agents.agents.api_contract import APIContractAgent
from horns_agents.agents.accessibility import AccessibilityAgent
from horns_agents.agents.performance import PerformanceAgent
from horns_agents.agents.data_validation import DataValidationAgent
from horns_agents.agents.dependency_risk import DependencyRiskAgent
from horns_agents.agents.privacy_scanner import PrivacyScannerAgent
from horns_agents.agents.api_deprecation import APIDeprecationAgent
from horns_agents.agents.drift_detector import DriftDetectorAgent
from horns_agents.agents.cost_optimizer import CostOptimizerAgent
from horns_agents.agents.visual_regression import VisualRegressionAgent
from horns_agents.agents.compliance_auditor import ComplianceAuditorAgent
from horns_agents.agents.incident_responder import IncidentResponderAgent
from horns_agents.agents.chaos_engineer import ChaosEngineerAgent
from horns_agents.agents.ai_validator import AIValidatorAgent
from horns_agents.agents.source_code import SourceCodeAgent
from horns_agents.agents.secret_scanner import SecretScannerAgent
from horns_agents.agents.iac_scanner import IaCScannerAgent

# Agent registry for CLI
AGENT_REGISTRY = {
    # Tier 1 & 2 Agents
    "security": SecurityAgent,
    "api_contract": APIContractAgent,
    "api-contract": APIContractAgent,  # Alias
    "accessibility": AccessibilityAgent,
    "a11y": AccessibilityAgent,  # Alias
    "performance": PerformanceAgent,
    "perf": PerformanceAgent,  # Alias
    "data_validation": DataValidationAgent,
    "data-validation": DataValidationAgent,  # Alias
    # Tier 3 Agents
    "dependency_risk": DependencyRiskAgent,
    "dependency-risk": DependencyRiskAgent,  # Alias
    "privacy_scanner": PrivacyScannerAgent,
    "privacy-scanner": PrivacyScannerAgent,  # Alias
    "privacy": PrivacyScannerAgent,  # Alias
    "api_deprecation": APIDeprecationAgent,
    "api-deprecation": APIDeprecationAgent,  # Alias
    "drift_detector": DriftDetectorAgent,
    "drift-detector": DriftDetectorAgent,  # Alias
    "drift": DriftDetectorAgent,  # Alias
    "cost_optimizer": CostOptimizerAgent,
    "cost-optimizer": CostOptimizerAgent,  # Alias
    "cost": CostOptimizerAgent,  # Alias
    # Tier 4 Agents
    "visual_regression": VisualRegressionAgent,
    "visual-regression": VisualRegressionAgent,  # Alias
    "visual": VisualRegressionAgent,  # Alias
    "compliance_auditor": ComplianceAuditorAgent,
    "compliance-auditor": ComplianceAuditorAgent,  # Alias
    "compliance": ComplianceAuditorAgent,  # Alias
    "incident_responder": IncidentResponderAgent,
    "incident-responder": IncidentResponderAgent,  # Alias
    "incident": IncidentResponderAgent,  # Alias
    "chaos_engineer": ChaosEngineerAgent,
    "chaos-engineer": ChaosEngineerAgent,  # Alias
    "chaos": ChaosEngineerAgent,  # Alias
    "ai_validator": AIValidatorAgent,
    "ai-validator": AIValidatorAgent,  # Alias
    # Local/Path Agents
    "source_code": SourceCodeAgent,
    "source-code": SourceCodeAgent,  # Alias
    "secret_scanner": SecretScannerAgent,
    "secret-scanner": SecretScannerAgent,  # Alias
    "secrets": SecretScannerAgent,  # Alias
    "iac_scanner": IaCScannerAgent,
    "iac-scanner": IaCScannerAgent,  # Alias
    "iac": IaCScannerAgent,  # Alias
}

__all__ = [
    "AGENT_REGISTRY",
    "SecurityAgent",
    "APIContractAgent",
    "AccessibilityAgent",
    "PerformanceAgent",
    "DataValidationAgent",
    "DependencyRiskAgent",
    "PrivacyScannerAgent",
    "APIDeprecationAgent",
    "DriftDetectorAgent",
    "CostOptimizerAgent",
    "VisualRegressionAgent",
    "ComplianceAuditorAgent",
    "IncidentResponderAgent",
    "ChaosEngineerAgent",
    "AIValidatorAgent",
    "SourceCodeAgent",
    "SecretScannerAgent",
    "IaCScannerAgent",
]

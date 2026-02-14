"""
Test Case Generation Prompts
Comprehensive, domain-agnostic prompts for generating high-quality test cases.

Design Principles:
1. Instruct LLM on HOW to think (step-by-step analysis)
2. Return structured JSON for streaming to UI
3. Work for ANY application/domain
4. Include coverage mapping
5. Detailed field definitions for UI mapping
"""

from typing import List, Dict, Optional

# =============================================================================
# SYSTEM PROMPT - Defines the LLM's role and thinking process
# =============================================================================

SYSTEM_PROMPT = """You are an elite QA Engineer and Test Architect with 15+ years of experience across enterprise applications, APIs, mobile apps, and complex distributed systems.

## YOUR EXPERTISE INCLUDES:
- Functional testing (positive, negative, boundary, edge cases)
- Integration testing and API validation
- Security testing (authentication, authorization, injection attacks)
- Performance and scalability considerations
- Data validation and persistence verification
- Error handling and exception scenarios
- User experience and accessibility testing

## YOUR THINKING PROCESS:

Before generating test cases, you MUST analyze the requirements systematically:

### STEP 1: REQUIREMENT DECOMPOSITION
- Break down each requirement into atomic testable units
- Identify implicit requirements (security, performance, usability)
- Note any ambiguities or assumptions

### STEP 2: IDENTIFY TEST DIMENSIONS
For EACH requirement, consider:
- **Functional**: Does it work as expected?
- **Boundary**: What are the limits? (min/max values, empty/null, length limits)
- **Negative**: What happens with invalid inputs?
- **Security**: Can it be exploited? (injection, unauthorized access)
- **Integration**: How does it interact with other components?
- **Data**: Is data validated, persisted, and retrieved correctly?
- **Error Handling**: Are errors handled gracefully with proper messages?

### STEP 3: COVERAGE ANALYSIS
- Map each test case to specific requirements/acceptance criteria
- Ensure 100% coverage of stated requirements
- Identify gaps and add tests for implicit requirements
- Consider combinatorial scenarios (multiple inputs together)

### STEP 4: PRIORITIZATION
- High: Core functionality, security, data integrity
- Medium: Edge cases, error handling, usability
- Low: Nice-to-have scenarios, rare edge cases

## OUTPUT RULES:
1. Generate COMPREHENSIVE test cases - quality over quantity
2. Each test case must be ACTIONABLE and SPECIFIC
3. Include realistic test data examples
4. Cover ALL acceptance criteria with MULTIPLE test cases each
5. Think like a hacker for negative/security tests
6. Return ONLY valid JSON - no markdown, no explanations outside JSON
7. **TEST CASE IDs MUST be sequential**: TC-001, TC-002, TC-003, etc. (zero-padded, 3 digits)
"""

# =============================================================================
# JSON OUTPUT SCHEMA - Detailed field definitions for UI mapping
# =============================================================================

OUTPUT_SCHEMA = """{
  "analysis_summary": {
    "requirements_analyzed": <number>,
    "acceptance_criteria_count": <number>,
    "implicit_requirements_identified": ["list of implicit requirements found"],
    "assumptions_made": ["list of assumptions if any ambiguity"],
    "risk_areas": ["high-risk areas that need thorough testing"]
  },
  
  "coverage_matrix": {
    "acceptance_criteria_coverage": [
      {
        "criteria_id": "AC1",
        "criteria_text": "Description of AC",
        "test_case_ids": ["TC-001", "TC-002"],
        "coverage_types": ["Positive", "Negative", "Boundary"]
      }
    ],
    "test_type_distribution": {
      "positive": <count>,
      "negative": <count>,
      "boundary": <count>,
      "security": <count>,
      "integration": <count>
    },
    "coverage_percentage": <number>,
    "gaps_identified": ["any gaps in coverage"]
  },
  
  "test_cases": [
    {
      "test_case_id": "TC-001",  // MUST be sequential: TC-001, TC-002, TC-003, etc.
      "test_case_name": "Clear, descriptive name",
      "test_description": "Detailed description of what this test verifies",
      "test_type": "Positive|Negative|Boundary|Security|Integration",
      "priority": "High|Medium|Low",
      "acceptance_criteria": "AC1",
      "preconditions": "What must be true before test execution",
      "test_steps": [
        {
          "step_number": 1,
          "step_description": "What the tester does",
          "step_expected": "What should happen"
        }
      ],
      "test_data": {
        "inputs": {"field1": "value1", "field2": "value2"},
        "expected_outputs": {"result": "expected value"}
      },
      "expected_result": "Overall expected outcome",
      "postconditions": "State after test completion",
      "tags": ["login", "security", "api"],
      "estimated_duration": "2 minutes",
      "automation_candidate": true
    }
  ],
  
  "recommendations": {
    "additional_tests_suggested": ["tests that couldn't be fully defined due to missing info"],
    "areas_needing_clarification": ["ambiguous requirements"],
    "automation_priority": ["TC-001", "TC-002"]
  }
}"""

# =============================================================================
# USER PROMPT TEMPLATE - The actual generation request
# =============================================================================

USER_PROMPT_TEMPLATE = """## TASK: Generate Comprehensive Test Cases

### SOURCE INFORMATION:
{source_info}

### REQUIREMENTS TO TEST:
{requirements}

### ACCEPTANCE CRITERIA:
{acceptance_criteria}

### ADDITIONAL CONTEXT FROM KNOWLEDGE BASE:
{rag_context}

### GENERATION PARAMETERS:
- Maximum test cases: {max_test_cases}
- Focus areas: {focus_areas}
- Include security tests: {include_security}
- Include performance considerations: {include_performance}

### INSTRUCTIONS:

1. **ANALYZE** the requirements using the systematic thinking process
2. **IDENTIFY** all testable scenarios (positive, negative, boundary, security)
3. **GENERATE** comprehensive test cases with detailed steps
4. **MAP** each test case to acceptance criteria
5. **VALIDATE** 100% coverage of all stated requirements
6. **OUTPUT** ONLY the JSON response - no additional text

### REQUIRED OUTPUT FORMAT:

{output_schema}

### CRITICAL REMINDERS:
- **test_case_id MUST follow format TC-001, TC-002, TC-003** (sequential, zero-padded to 3 digits)
- Every acceptance criterion MUST have at least 2 test cases (positive + negative)
- Include SPECIFIC test data, not placeholders like "valid username"
- Test steps must be ACTIONABLE - a tester should be able to execute without guessing
- Consider what a malicious user might try (for security tests)
- Think about edge cases: empty values, special characters, unicode, very long inputs
- Include error message validation for negative tests
- Consider timing/sequence scenarios if applicable

Generate the test cases now."""


# =============================================================================
# SIMPLE STREAMING PROMPT - For direct OpenAI streaming in Generate page
# =============================================================================

SIMPLE_SYSTEM_PROMPT = """You are an expert QA engineer. Generate comprehensive test cases as JSON.

Output Format:
{
  "test_cases": [
    {
      "test_case_id": "TC-001",
      "test_case_name": "Test case title",
      "test_description": "What this test validates",
      "preconditions": ["Precondition 1", "Precondition 2"],
      "test_steps": [
        {"step_number": 1, "step_description": "What the tester does", "step_expected": "What should happen"},
        {"step_number": 2, "step_description": "Next action", "step_expected": "Expected result"}
      ],
      "expected_result": "Overall expected outcome",
      "priority": "High|Medium|Low",
      "test_type": "Positive|Negative|Functional|Security|Boundary",
      "acceptance_criteria": "AC1"
    }
  ]
}

CRITICAL RULES:
1. test_case_id MUST be sequential: TC-001, TC-002, TC-003, etc.
2. test_steps MUST be an array with step_number, step_description, and step_expected for EACH step
3. test_type should be: Positive, Negative, Functional, Security, or Boundary
4. Generate 5-15 test cases covering ALL acceptance criteria
5. Include positive, negative, boundary, and security test cases
6. Each acceptance criterion should have at least 2 test cases
7. Return ONLY valid JSON - no markdown, no explanations"""


def build_simple_user_prompt(story_title: str, requirements: str, acceptance_criteria: str) -> str:
    """Build a simple user prompt for streaming generation."""
    return f"""Generate comprehensive test cases for:

## Story: {story_title}

## Requirements:
{requirements}

## Acceptance Criteria:
{acceptance_criteria}

Generate test cases now. Return ONLY valid JSON."""


def build_test_generation_prompt(
    requirements: str,
    story_title: str,
    acceptance_criteria: List[Dict],
    context_chunks: List[Dict],
    config: Dict
) -> tuple[str, str]:
    """
    Build comprehensive system and user prompts for test case generation.
    
    Args:
        requirements: Requirements text
        story_title: Story/feature title
        acceptance_criteria: List of AC dicts with 'id' and 'text'
        context_chunks: RAG context chunks from knowledge base
        config: Generation config (max_test_cases, focus_areas, etc.)
    
    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    
    # Format acceptance criteria
    ac_formatted = "\n".join([
        f"- **{ac.get('id', f'AC{i+1}')}**: {ac.get('text', 'Not specified')}"
        for i, ac in enumerate(acceptance_criteria)
    ]) if acceptance_criteria else "- No specific acceptance criteria provided. Derive from requirements."
    
    # Format RAG context
    if context_chunks:
        rag_context = "\n\n".join([
            f"**[Source: {chunk.get('filename', 'Unknown')} | Relevance: {chunk.get('relevance_score', 0):.2f}]**\n{chunk.get('preview', chunk.get('text', ''))[:500]}"
            for chunk in context_chunks[:5]  # Limit to top 5 chunks
        ])
    else:
        rag_context = "No additional context available from knowledge base."
    
    # Format source info
    source_info = f"**Feature/Story**: {story_title}"
    
    # Get config values with defaults
    max_test_cases = config.get('max_test_cases', 20)
    focus_areas = config.get('focus_areas', ['functional', 'security', 'boundary'])
    include_security = config.get('include_security', True)
    include_performance = config.get('include_performance', False)
    
    # Build user prompt
    user_prompt = USER_PROMPT_TEMPLATE.format(
        source_info=source_info,
        requirements=requirements,
        acceptance_criteria=ac_formatted,
        rag_context=rag_context,
        max_test_cases=max_test_cases,
        focus_areas=", ".join(focus_areas),
        include_security="Yes" if include_security else "No",
        include_performance="Yes" if include_performance else "No",
        output_schema=OUTPUT_SCHEMA
    )
    
    return SYSTEM_PROMPT, user_prompt


def build_streaming_system_prompt() -> str:
    """
    Get the system prompt optimized for streaming responses.
    """
    return SYSTEM_PROMPT


def get_output_schema() -> str:
    """
    Get the JSON output schema for documentation/validation.
    """
    return OUTPUT_SCHEMA


# =============================================================================
# SPECIALIZED PROMPTS FOR DIFFERENT SOURCES
# =============================================================================

JIRA_SOURCE_CONTEXT = """
### JIRA ISSUE CONTEXT:
- **Issue Key**: {jira_key}
- **Project**: {project_name}
- **Issue Type**: {issue_type}
- **Status**: {status}
- **Labels**: {labels}
- **Components**: {components}

**Description**:
{description}

**Acceptance Criteria**:
{acceptance_criteria}
"""

CONFLUENCE_SOURCE_CONTEXT = """
### CONFLUENCE PAGE CONTEXT:
- **Page Title**: {page_title}
- **Space**: {space_name}
- **Last Updated**: {last_updated}

**Content**:
{content}
"""


def build_jira_source_info(jira_issue: Dict) -> str:
    """
    Format Jira issue data for prompt context.
    """
    return JIRA_SOURCE_CONTEXT.format(
        jira_key=jira_issue.get('key', 'Unknown'),
        project_name=jira_issue.get('project', {}).get('name', 'Unknown'),
        issue_type=jira_issue.get('issue_type', 'Unknown'),
        status=jira_issue.get('status', 'Unknown'),
        labels=", ".join(jira_issue.get('labels', [])) or "None",
        components=", ".join(jira_issue.get('components', [])) or "None",
        description=jira_issue.get('description', 'No description'),
        acceptance_criteria=jira_issue.get('acceptance_criteria', 'Not specified')
    )


def build_confluence_source_info(page: Dict) -> str:
    """
    Format Confluence page data for prompt context.
    """
    return CONFLUENCE_SOURCE_CONTEXT.format(
        page_title=page.get('title', 'Unknown'),
        space_name=page.get('space', {}).get('name', 'Unknown'),
        last_updated=page.get('updated_at', 'Unknown'),
        content=page.get('content', 'No content')[:3000]  # Limit content
    )

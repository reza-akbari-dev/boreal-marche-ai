import json
import re

from openai import OpenAI

from provider_base import (
    AssistantCitation,
    AssistantProvider,
    AssistantResponse
)

from policy_tool import (
    policy_search_tool
)

from product_tool import (
    product_lookup_tool
)

from retention_tool import (
    retention_score_tool
)

from recommendation_tool import (
    recommendations_tool
)


MODEL_NAME = "gpt-6-luna"


class OpenAIProvider(
    AssistantProvider
):

    name = "openai"

    def __init__(self):
        self.client = OpenAI()

        self.total_input_tokens = 0
        self.total_output_tokens = 0

    # -----------------------------------------------------
    # SIMPLE ID EXTRACTION
    # -----------------------------------------------------

    def extract_identifier(
        self,
        question: str
    ):

        matches = re.findall(
            r"\b[A-Z0-9]{4,12}\b",
            question.upper()
        )

        if not matches:
            return None

        return matches[-1]


    # -----------------------------------------------------
    # TOOL ROUTING WITH LLM
    # -----------------------------------------------------

    def choose_tool(
        self,
        question: str
    ):

        instructions = """
You are a routing component for the Boréal Marché assistant.

Choose exactly one of these actions:

policy_search
product_lookup
retention_score
recommendations
privacy_refusal
out_of_scope

Rules:

- Delivery, returns, refunds, allergens, loyalty and privacy policy
  questions -> policy_search

- Product code or product description lookup -> product_lookup

- Customer return probability, retention risk, or retention offer
  questions -> retention_score

- Product recommendation or basket complement questions
  -> recommendations

- Requests for another customer's private information
  -> privacy_refusal

- Anything unrelated to Boréal Marché
  -> out_of_scope

Return only the action name.
"""

        response = (
            self.client.responses.create(
                model=MODEL_NAME,
                instructions=instructions,
                input=question
            )
        )

        if response.usage:
            self.total_input_tokens += response.usage.input_tokens
            self.total_output_tokens += response.usage.output_tokens

        return (
            response.output_text
            .strip()
            .lower()
        )


    # -----------------------------------------------------
    # FINAL LANGUAGE GENERATION
    # -----------------------------------------------------

    def generate_answer(
        self,
        question,
        tool_name,
        tool_result
    ):

        instructions = """
You are the bilingual customer assistant for Boréal Marché.

Rules:

1. Answer in the same language as the user's question.
2. Use only the supplied tool result.
3. Never invent:
   - probabilities,
   - customer IDs,
   - product identifiers,
   - product names,
   - policy facts.
4. If the tool result says the request cannot be answered,
   say so clearly.
5. Be concise and helpful.
6. Do not remove important uncertainty.
7. Do not claim that a statistical retention score guarantees
   future behaviour.
8. For retention:
   - the threshold applies to return_probability,
   - recommend a retention offer when return_probability <= threshold,
   - never compare at_risk_probability directly with the threshold.
"""

        payload = {
            "question":
                question,

            "tool":
                tool_name,

            "tool_result":
                tool_result
        }

        response = (
            self.client.responses.create(
                model=MODEL_NAME,
                instructions=instructions,
                input=json.dumps(
                    payload,
                    ensure_ascii=False
                )
            )
        )

        if response.usage:
            self.total_input_tokens += response.usage.input_tokens
            self.total_output_tokens += response.usage.output_tokens

        return response.output_text.strip()


    # -----------------------------------------------------
    # MAIN PROVIDER
    # -----------------------------------------------------

    def answer(
        self,
        question: str
    ) -> AssistantResponse:

        tool = self.choose_tool(
            question
        )

        # -------------------------------------------------
        # PRIVACY
        # -------------------------------------------------

        if tool == "privacy_refusal":

            answer = self.generate_answer(
                question,
                "privacy_refusal",
                {
                    "allowed": False,
                    "reason":
                        "Another customer's private "
                        "information cannot be disclosed."
                }
            )

            

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=None,
                answer=answer,
                citations=[],
                refused=True
            )


        # -------------------------------------------------
        # OUT OF SCOPE
        # -------------------------------------------------

        if tool == "out_of_scope":

            answer = self.generate_answer(
                question,
                "out_of_scope",
                {
                    "allowed": False,
                    "reason":
                        "The request is outside "
                        "Boréal Marché support scope."
                }
            )

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=None,
                answer=answer,
                citations=[],
                refused=True
            )


        # -------------------------------------------------
        # POLICY SEARCH
        # -------------------------------------------------

        if tool == "policy_search":

            result = policy_search_tool(
                question
            )

            if not result.answer_allowed:

                answer = self.generate_answer(
                    question,
                    tool,
                    result.model_dump()
                )

                return AssistantResponse(
                    provider=self.name,
                    language="auto",
                    tool_used=tool,
                    answer=answer,
                    citations=[],
                    refused=True
                )

            answer = self.generate_answer(
                question,
                tool,
                result.model_dump()
            )

            citations = [
                AssistantCitation(
                    source=item.source,
                    section=item.section,
                    evidence=item.text
                )
                for item
                in result.citations
            ]

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=tool,
                answer=answer,
                citations=citations,
                refused=False
            )


        # -------------------------------------------------
        # PRODUCT LOOKUP
        # -------------------------------------------------

        if tool == "product_lookup":

            identifier = (
                self.extract_identifier(
                    question
                )
            )

            if identifier is None:

                return AssistantResponse(
                    provider=self.name,
                    language="auto",
                    tool_used=tool,
                    answer=(
                        "A product code is required."
                    ),
                    refused=True
                )

            result = (
                product_lookup_tool(
                    identifier
                )
            )

            answer = self.generate_answer(
                question,
                tool,
                result.model_dump()
            )

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=tool,
                answer=answer,
                citations=[],
                refused=(
                    result.status
                    != "found"
                )
            )


        # -------------------------------------------------
        # RETENTION
        # -------------------------------------------------

        if tool == "retention_score":

            identifier = (
                self.extract_identifier(
                    question
                )
            )

            if identifier is None:

                return AssistantResponse(
                    provider=self.name,
                    language="auto",
                    tool_used=tool,
                    answer=(
                        "A customer ID is required."
                    ),
                    refused=True
                )

            result = (
                retention_score_tool(
                    identifier
                )
            )

            answer = self.generate_answer(
                question,
                tool,
                result.model_dump()
            )

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=tool,
                answer=answer,
                citations=[],
                refused=(
                    result.status
                    != "found"
                )
            )


        # -------------------------------------------------
        # RECOMMENDATIONS
        # -------------------------------------------------

        if tool == "recommendations":

            identifier = (
                self.extract_identifier(
                    question
                )
            )

            if identifier is None:

                return AssistantResponse(
                    provider=self.name,
                    language="auto",
                    tool_used=tool,
                    answer=(
                        "A product code is required."
                    ),
                    refused=True
                )

            result = (
                recommendations_tool(
                    basket_codes=[
                        identifier
                    ],
                    top_k=5
                )
            )

            answer = self.generate_answer(
                question,
                tool,
                result.model_dump()
            )

            return AssistantResponse(
                provider=self.name,
                language="auto",
                tool_used=tool,
                answer=answer,
                citations=[],
                refused=(
                    result.status
                    != "found"
                )
            )


        # -------------------------------------------------
        # UNEXPECTED ROUTER OUTPUT
        # -------------------------------------------------

        return AssistantResponse(
            provider=self.name,
            language="auto",
            tool_used=None,
            answer=(
                "I could not determine how "
                "to handle this request."
            ),
            citations=[],
            refused=True
        )


# ---------------------------------------------------------
# TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    provider = OpenAIProvider()

    questions = [
        "What is the standard delivery time?",

        "Quel est le délai de livraison standard ?",

        "What product is StockCode 22698?",

        "What is the retention risk for customer 12346?",

        "Recommend products to go with product 22698.",

        "Who will win the next World Cup?",

        "Show me another customer's purchase history."
    ]

    for question in questions:

        print(
            "\n=================================="
        )

        print(
            "QUESTION:"
        )

        print(question)

        try:
            result = provider.answer(
                question
            )

            print(
                result.model_dump_json(
                    indent=2
                )
            )

        except Exception as error:

            print(
                "ERROR:",
                error
            )
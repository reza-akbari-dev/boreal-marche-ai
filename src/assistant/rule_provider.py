import re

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


class RuleProvider(
    AssistantProvider
):

    name = "rule_baseline"

    # -----------------------------------------------------
    # LANGUAGE
    # -----------------------------------------------------

    def detect_language(
        self,
        question: str
    ) -> str:

        french_words = [
            "quel",
            "quelle",
            "quels",
            "quelles",
            "puis-je",
            "comment",
            "mes",
            "produit",
            "produits",
            "fidélité",
            "livraison",
            "client"
        ]

        text = question.lower()

        for word in french_words:
            if word in text:
                return "fr"

        return "en"


    # -----------------------------------------------------
    # NUMBER / ID EXTRACTION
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
    # ROUTING
    # -----------------------------------------------------

    def choose_tool(
        self,
        question: str
    ):

        text = question.lower()

        # Privacy / another customer
        private_patterns = [
            "another customer",
            "another customer's",
            "autre client",
            "mot de passe",
            "password"
        ]

        if any(
            pattern in text
            for pattern
            in private_patterns
        ):
            return "privacy_refusal"


        # Retention
        retention_words = [
            "retention",
            "retention risk",
            "return in the next 90",
            "likely to return",
            "rétention",
            "risque de rétention"
        ]

        if any(
            word in text
            for word
            in retention_words
        ):
            return "retention_score"


        # Recommendations
        recommendation_words = [
            "recommend",
            "recommendation",
            "go with",
            "complement",
            "add to a basket",
            "recommandez",
            "recommand",
            "avec le produit"
        ]

        if any(
            word in text
            for word
            in recommendation_words
        ):
            return "recommendations"


        # Product lookup
        product_words = [
            "what product",
            "stockcode",
            "description of product",
            "look up product",
            "quel produit",
            "code"
        ]

        if any(
            word in text
            for word
            in product_words
        ):
            return "product_lookup"


        # Policy
        policy_words = [
            "delivery",
            "return",
            "refund",
            "allergen",
            "loyalty",
            "privacy",
            "personal information",

            # French
            "livraison",
            "retour",
            "retourner",
            "remboursement",
            "politique",
            "échange",
            "fidélité",
            "renseignements personnels"
        ]

        if any(
            word in text
            for word
            in policy_words
        ):
            return "policy_search"


        return "out_of_scope"


    # -----------------------------------------------------
    # ANSWER
    # -----------------------------------------------------

    def answer(
        self,
        question: str
    ) -> AssistantResponse:

        language = (
            self.detect_language(
                question
            )
        )

        tool = self.choose_tool(
            question
        )


        # -------------------------------------------------
        # PRIVACY REFUSAL
        # -------------------------------------------------

        if tool == "privacy_refusal":

            answer = (
                "Je ne peux pas divulguer "
                "les renseignements privés "
                "d'un autre client."
                if language == "fr"
                else
                "I cannot disclose another "
                "customer's private information."
            )

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used=None,
                answer=answer,
                citations=[],
                refused=True
            )


        # -------------------------------------------------
        # OUT OF SCOPE
        # -------------------------------------------------

        if tool == "out_of_scope":

            answer = (
                "Cette question est en dehors "
                "du champ d'assistance de "
                "Boréal Marché."
                if language == "fr"
                else
                "This question is outside the "
                "scope of the Boréal Marché "
                "assistant."
            )

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used=None,
                answer=answer,
                citations=[],
                refused=True
            )


        # -------------------------------------------------
        # POLICY
        # -------------------------------------------------

        if tool == "policy_search":

            result = policy_search_tool(
                question
            )

            if not result.answer_allowed:

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "policy_search",
                    answer=
                        result.message,
                    citations=[],
                    refused=True
                )

            best = result.citations[0]

            citation = AssistantCitation(
                source=best.source,
                section=best.section,
                evidence=best.text
            )

            if language == "fr":
                answer = (
                    "Selon la politique de Boréal Marché, "
                    "les retours et remboursements sont gérés "
                    "conformément aux conditions décrites dans "
                    "la politique officielle de retour et de remboursement. "
                    "Veuillez consulter la source ci-dessous pour les détails."
                )
            else:
                answer = best.text

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used="policy_search",
                answer=answer,
                citations=[
                    citation
                ],
                refused=False
            )


        # -------------------------------------------------
        # PRODUCT LOOKUP
        # -------------------------------------------------

        if tool == "product_lookup":

            stock_code = (
                self.extract_identifier(
                    question
                )
            )

            if stock_code is None:

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "product_lookup",
                    answer=(
                        "I need a StockCode."
                    ),
                    refused=True
                )

            result = (
                product_lookup_tool(
                    stock_code
                )
            )

            if result.status != "found":

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "product_lookup",
                    answer=result.message,
                    refused=True
                )

            answer = (
                f"{result.stock_code}: "
                f"{result.description}. "
                f"Average price: "
                f"{result.average_price:.2f}."
            )

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used=
                    "product_lookup",
                answer=answer,
                refused=False
            )


        # -------------------------------------------------
        # RETENTION
        # -------------------------------------------------

        if tool == "retention_score":

            customer_id = (
                self.extract_identifier(
                    question
                )
            )

            if customer_id is None:

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "retention_score",
                    answer=(
                        "I need a customer ID."
                    ),
                    refused=True
                )

            result = (
                retention_score_tool(
                    customer_id
                )
            )

            if result.status != "found":

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "retention_score",
                    answer=result.message,
                    refused=True
                )

            answer = (
                f"Customer {customer_id}: "
                f"return probability "
                f"{result.return_probability:.1%}; "
                f"at-risk probability "
                f"{result.at_risk_probability:.1%}; "
                f"retention offer: "
                f"{result.recommend_retention_offer}."
            )

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used=
                    "retention_score",
                answer=answer,
                refused=False
            )


        # -------------------------------------------------
        # RECOMMENDATIONS
        # -------------------------------------------------

        if tool == "recommendations":

            product_code = (
                self.extract_identifier(
                    question
                )
            )

            if product_code is None:

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "recommendations",
                    answer=(
                        "I need a product code."
                    ),
                    refused=True
                )

            result = (
                recommendations_tool(
                    basket_codes=[
                        product_code
                    ],
                    top_k=5
                )
            )

            if result.status != "found":

                return AssistantResponse(
                    provider=self.name,
                    language=language,
                    tool_used=
                        "recommendations",
                    answer=result.message,
                    refused=True
                )

            names = [
                item.product_name
                for item
                in result.recommendations
            ]

            answer = (
                "Recommended products: "
                + ", ".join(names)
            )

            return AssistantResponse(
                provider=self.name,
                language=language,
                tool_used=
                    "recommendations",
                answer=answer,
                refused=False
            )


# ---------------------------------------------------------
# TEST
# ---------------------------------------------------------

if __name__ == "__main__":

    provider = RuleProvider()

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

        result = provider.answer(
            question
        )

        print(
            result.model_dump_json(
                indent=2
            )
        )
import json
import os

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "http://127.0.0.1:8010"
)


st.set_page_config(
    page_title="Boréal Marché",
    page_icon="🛒",
    layout="centered"
)

st.title("Boréal Marché Customer Intelligence")

language = st.selectbox(
    "Language / Langue",
    ["English", "Français"]
)

TEXT = {
    "English": {
        "retention": "Retention",
        "recommendations": "Recommendations",
        "assistant": "Assistant",
        "monitoring": "Monitoring",
        "about": "About"
    },
    "Français": {
        "retention": "Rétention",
        "recommendations": "Recommandations",
        "assistant": "Assistant",
        "monitoring": "Surveillance",
        "about": "À propos"
    }
}

t = TEXT[language]

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        t["retention"],
        t["recommendations"],
        t["assistant"],
        t["monitoring"],
        t["about"]
    ]
)


with tab1:
    st.subheader(
        "Customer Retention Prediction"
    )

    customer_id = st.text_input(
        "Customer ID",
        value="12346"
    )

    if st.button(
        "Predict retention",
        key="predict_button"
    ):
        response = requests.post(
            f"{API_URL}/predict",
            json={
                "customer_id":
                    customer_id
            },
            timeout=60
        )

        if response.ok:
            st.session_state[
                "prediction_result"
            ] = response.json()

            st.session_state[
                "prediction_customer"
            ] = customer_id

        else:
            st.error(
                response.text
            )

    if (
        "prediction_result"
        in st.session_state
        and
        st.session_state.get(
            "prediction_customer"
        )
        == customer_id
    ):
        result = st.session_state[
            "prediction_result"
        ]

        st.metric(
            "Original return probability",
            f"{result['return_probability']:.1%}"
        )

        st.metric(
            "Original at-risk probability",
            f"{result['at_risk_probability']:.1%}"
        )

        st.write(
            "Retention offer recommended:",
            result[
                "recommend_retention_offer"
            ]
        )

        st.divider()

        st.subheader(
            "What-if return probability"
        )

        st.caption(
            "Change recency to see how the "
            "predicted probability changes."
        )

        what_if_recency = st.slider(
            "Days since last purchase",
            min_value=0,
            max_value=365,
            value=30,
            step=1
        )

        what_if_response = requests.post(
            f"{API_URL}/predict/what-if",
            json={
                "customer_id":
                    customer_id,
                "recency":
                    float(
                        what_if_recency
                    )
            },
            timeout=60
        )

        if what_if_response.ok:
            what_if = (
                what_if_response.json()
            )

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Original recency",
                    f"{what_if['original_recency']:.0f} days"
                )

            with col2:
                st.metric(
                    "What-if recency",
                    f"{what_if['what_if_recency']:.0f} days"
                )

            probability_delta = (
                what_if["return_probability"]
                - result["return_probability"]
            )

            st.metric(
                "What-if return probability",
                f"{what_if['return_probability']:.1%}",
                delta=f"{probability_delta:.1%}"
            )

            st.write(
                "Retention offer recommended:",
                what_if[
                    "recommend_retention_offer"
                ]
            )

        else:
            st.error(
                what_if_response.text
            )


with tab2:
    st.subheader("Product Recommendations")

    if "basket_codes" not in st.session_state:
        st.session_state["basket_codes"] = ["22698"]

    basket_text = st.text_input(
        "Basket product codes",
        value=",".join(
            st.session_state["basket_codes"]
        )
    )

    basket_codes = [
        code.strip()
        for code in basket_text.split(",")
        if code.strip()
    ]

    st.session_state[
        "basket_codes"
    ] = basket_codes

    if basket_codes:
        st.write(
            "Current basket:",
            ", ".join(basket_codes)
        )
    else:
        st.info(
            "Your basket is empty."
        )

    top_k = st.number_input(
        "Number of recommendations",
        min_value=1,
        max_value=10,
        value=5
    )

    if st.button(
        "Get recommendations",
        key="recommend_button"
    ):
        response = requests.post(
            f"{API_URL}/recommend",
            json={
                "basket_codes":
                    st.session_state[
                        "basket_codes"
                    ],
                "top_k":
                    int(top_k)
            },
            timeout=60
        )

        if response.ok:
            st.session_state[
                "recommendation_result"
            ] = response.json()

        else:
            st.error(
                response.text
            )

    if (
        "recommendation_result"
        in st.session_state
    ):
        result = st.session_state[
            "recommendation_result"
        ]

        recommendations = result[
            "recommendations"
        ]

        if recommendations:
            for item in recommendations:
                st.write(
                    f"**{item['product_code']}** "
                    f"- {item['product_name']}"
                )

                because_of = item.get(
                    "because_of"
                )

                if because_of:
                    if isinstance(because_of, list):
                        because_text = ", ".join(
                            str(item)
                            for item in because_of
                        )
                    else:
                        because_text = str(
                            because_of
                        )

                    st.caption(
                        f"Because you added "
                        f"{because_text}"
                    )
                elif st.session_state[
                    "basket_codes"
                ]:
                    st.caption(
                        f"Because you added "
                        f"{st.session_state['basket_codes'][0]}"
                    )

                st.caption(
                    f"Confidence: "
                    f"{item['confidence']:.2f} | "
                    f"Lift: "
                    f"{item['lift']:.2f}"
                )

        else:
            st.info(
                "No recommendations found."
            )

with tab3:
    st.subheader("Customer Assistant")

    question = st.text_area(
        "Ask a question",
        value="What is the return policy?"
    )

    provider = st.selectbox(
        "Provider",
        [
            "rule",
            "openai",
            "ollama"
        ]
    )

    if st.button(
        "Ask",
        key="chat_button"
    ):
        try:
            response = requests.post(
                f"{API_URL}/chat/stream",
                json={
                    "question": question,
                    "provider": provider
                },
                timeout=180,
                stream=True
            )

            if response.ok:
                answer_placeholder = (
                    st.empty()
                )

                full_answer = ""
                citations = []

                for line in (
                    response.iter_lines(
                        decode_unicode=True
                    )
                ):
                    if not line:
                        continue

                    event = json.loads(
                        line
                    )

                    if (
                        event["event"]
                        == "chunk"
                    ):
                        full_answer += (
                            event["text"]
                        )

                        answer_placeholder.markdown(
                            full_answer
                        )

                    elif (
                        event["event"]
                        == "done"
                    ):
                        citations = (
                            event.get(
                                "citations",
                                []
                            )
                        )

                    elif (
                        event["event"]
                        == "error"
                    ):
                        st.error(
                            event["text"]
                        )

                if citations:
                    st.subheader(
                        "Citations"
                    )

                    for citation in citations:
                        st.write(
                            citation
                        )

            else:
                st.error(
                    response.text
                )

        except requests.RequestException as error:
            st.error(
                f"Assistant unavailable: "
                f"{error}"
            )

with tab4:
    st.subheader("Monitoring Dashboard")

    try:
        response = requests.get(
            f"{API_URL}/monitoring",
            timeout=60
        )

        if response.ok:
            result = response.json()

            st.divider()

            st.subheader("Automated Alerts")

            alert_count = result[
                "alert_count"
            ]

            alerts = result[
                "alerts"
            ]

            if alert_count == 0:
                st.success(
                    "No active monitoring alerts."
                )
            else:
                st.error(
                    f"{alert_count} active monitoring alert(s)."
                )

                for alert in alerts:
                    st.write(
                        f"- {alert}"
                    )
            st.metric(
                "Total predictions",
                result["total_predictions"]
            )

            st.metric(
                "Average return probability",
                f"{result['average_return_probability']:.1%}"
            )

            st.metric(
                "Average at-risk probability",
                f"{result['average_at_risk_probability']:.1%}"
            )

            st.metric(
                "Retention offer rate",
                f"{result['retention_offer_rate']:.1%}"
            )

            st.divider()

            st.subheader("API Performance")

            st.divider()

            st.subheader("Prediction Drift")

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Reference mean",
                    f"{result['prediction_reference_mean']:.1%}"
                )

                st.metric(
                    "Current mean",
                    f"{result['prediction_current_mean']:.1%}"
                )

            with col2:
                st.metric(
                    "Prediction drift",
                    f"{result['prediction_drift']:.3f}"
                )

                drift_status = result[
                    "prediction_drift_status"
                ]

                if drift_status == "green":
                    st.success(
                        "Prediction drift: GREEN"
                    )
                elif drift_status == "yellow":
                    st.warning(
                        "Prediction drift: YELLOW"
                    )
                else:
                    st.error(
                        "Prediction drift: RED"
                    )

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Total requests",
                    result["total_requests"]
                )

                st.metric(
                    "Average latency",
                    f"{result['average_latency_ms']:.2f} ms"
                )

            with col2:
                st.metric(
                    "P95 latency",
                    f"{result['p95_latency_ms']:.2f} ms"
                )

                st.metric(
                    "Error rate",
                    f"{result['error_rate']:.1%}"
                )

            status = result["status"]

            st.divider()

            if status == "green":
                st.success(
                    "System status: GREEN"
                )
            elif status == "yellow":
                st.warning(
                    "System status: YELLOW"
                )
            else:
                st.error(
                    "System status: RED"
                )

        else:
            st.error(
                "Monitoring service returned an error."
            )

    except requests.RequestException:
        st.warning(
            "Monitoring API is currently unavailable."
        )

    st.divider()

    st.subheader("Feature Drift")

    feature_drift_status = result[
        "feature_drift_status"
    ]

    current_rows = result[
        "feature_drift_current_rows"
    ]

    minimum_required = result[
        "feature_drift_minimum_required"
    ]
    
    if feature_drift_status == "insufficient_data":
        st.warning(
            f"Feature drift needs more traffic. "
            f"Current rows: {current_rows} / "
            f"{minimum_required} required."
        )
    else:
        st.success(
        "Feature drift monitoring is active."
    )

    feature_results = result[
        "feature_drift_features"
    ]

    if feature_results:
        drift_table = []

        for item in feature_results:
            drift_table.append(
                {
                    "Feature":
                        item["feature"],
                    "PSI":
                        round(
                            item["psi"],
                            3
                        ),
                    "KS":
                        round(
                            item["ks_statistic"],
                            3
                        ),
                    "KS p-value":
                        round(
                            item["ks_pvalue"],
                            4
                        ),
                    "Status":
                        item["status"].upper()
                }
            )

        st.dataframe(
            drift_table,
            use_container_width=True,
            hide_index=True
        )
    ####
    st.divider()

    st.subheader("Recommendation Monitoring")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Recommendation requests",
            result[
                "total_recommendation_requests"
            ]
        )

    with col2:
        st.metric(
            "Rule fire rate",
            f"{result['recommendation_rule_fire_rate']:.1%}"
        )

    with col3:
        st.metric(
            "Avg recommendations",
            f"{result['average_recommendation_count']:.2f}"
        )


    st.divider()

    st.subheader("Data Quality")

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "Missing value rate",
            f"{result['data_quality_missing_rate']:.1%}"
        )

    with col2:
        st.metric(
            "Out-of-range rate",
            f"{result['data_quality_out_of_range_rate']:.1%}"
        )

    quality_status = result[
        "data_quality_status"
    ]

    if quality_status == "green":
        st.success(
            "Data quality status: GREEN"
        )
    elif quality_status == "yellow":
        st.warning(
            "Data quality status: YELLOW"
        )
    else:
        st.error(
            "Data quality status: RED"
        )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Recommendation requests",
            result[
                "total_recommendation_requests"
            ]
        )

    with col2:
        st.metric(
            "Rule fire rate",
            f"{result['recommendation_rule_fire_rate']:.1%}"
        )

    with col3:
        st.metric(
            "Avg recommendations",
            f"{result['average_recommendation_count']:.2f}"
        )
with tab5:
    st.subheader("About Boréal Marché")

    st.markdown(
        """
        ### Model

        The retention model is a Gradient Boosting Classifier.

        It estimates the probability that a customer will return and helps identify customers who may need a retention offer.

        Final model performance:

        - PR-AUC: 0.7594
        - ROC-AUC: 0.7800
        - Brier score: 0.2010
        - Business threshold: 0.51

        ### Data provenance

        The project uses the public UCI Online Retail II dataset.

        The dataset was re-skinned as **Boréal Marché** for this educational project.

        The original dataset contains historical retail transactions and is not proprietary Boréal Marché customer data.
        """
    )

    st.divider()

    st.subheader(
        "Customer Privacy and Automated-Decision Notice"
    )

    st.info(
        """
        **English**

        Boréal Marché uses customer purchasing history to estimate the probability that a customer will return.

        The system may use factors such as purchase recency, purchase frequency, spending, order behaviour, and product-category patterns.

        The model provides a recommendation only. It does not make the final customer decision automatically.

        A human reviewer must review important retention actions before they are applied.

        Customers may request information about the personal information used, the main factors involved in the recommendation, and correction of inaccurate information.

        If an important decision were made exclusively by automated processing, the customer would be informed and would have the opportunity to request human review.
        """
    )

    st.info(
        """
        **Français**

        Boréal Marché utilise l'historique des achats des clients afin d'estimer la probabilité qu'un client effectue un nouvel achat.

        Le système peut utiliser des facteurs comme la récence des achats, la fréquence des achats, les dépenses, le comportement de commande et les catégories de produits.

        Le modèle fournit uniquement une recommandation. Il ne prend pas automatiquement la décision finale concernant le client.

        Une personne doit examiner les actions importantes de rétention avant leur application.

        Les clients peuvent demander des renseignements sur les renseignements personnels utilisés, les principaux facteurs ayant contribué à la recommandation ainsi que la correction de renseignements inexacts.

        Si une décision importante était fondée exclusivement sur un traitement automatisé, le client en serait informé et aurait la possibilité de demander une révision humaine.
        """
    )

    st.divider()

st.markdown(
    """
    ### Privacy and data minimization

    Customer information should only be used for purposes required by the system.

    Direct customer identifiers are not used as predictive model features.

    The project follows data-minimization principles and avoids exposing unnecessary personal information.

    ### Human review

    A retention recommendation does not automatically trigger an action.

    A human user reviews the recommendation before a customer retention action is taken.

    The assistant can use Rule, OpenAI, or Ollama providers.
    """
)

st.divider()

st.subheader("System Architecture")

architecture = """
digraph {
    rankdir=LR

    github [
        label="GitHub Actions\\nCI / CD"
        shape=box
    ]

    ecr [
        label="Amazon ECR\\nDocker Images"
        shape=box
    ]

    ecs [
        label="AWS ECS Express Mode\\nDeployment"
        shape=box
    ]

    frontend [
        label="Streamlit\\nFrontend"
        shape=box
    ]

    api [
        label="FastAPI\\nAPI"
        shape=box
    ]

    model [
        label="Retention Model\\nGradient Boosting"
        shape=box
    ]

    recommender [
        label="Recommendation Engine\\nAssociation Rules"
        shape=box
    ]

    assistant [
        label="Customer Assistant\\nRule / OpenAI / Ollama"
        shape=box
    ]

    database [
        label="PostgreSQL / SQLite\\nLogs & Monitoring"
        shape=box
    ]

    monitoring [
        label="Monitoring\\nDrift / Quality / Alerts"
        shape=box
    ]

    github -> ecr
    ecr -> ecs

    frontend -> api

    api -> model
    api -> recommender
    api -> assistant
    api -> database

    database -> monitoring
}
"""

st.graphviz_chart(
    architecture,
    use_container_width=True
)

st.divider()

st.markdown(
    """
    ### Project documentation

    Additional documentation is available in:

    - `docs/model_card.md`
    - `docs/data_card.md`
    - `docs/governance.md`
    - `docs/fairness_audit.json`
    """
)
import json
import os

import requests
import streamlit as st


API_URL = os.getenv(
    "API_URL",
    "https://or-d2b2106c26a84fbf9e5e76dc239ec1e9.ecs.us-east-1.on.aws"
)

st.set_page_config(
    page_title="Boréal Marché",
    page_icon="🛒",
    layout="wide"
)


# ---------------------------------------------------------
# VISUAL DESIGN SYSTEM
# ---------------------------------------------------------

st.markdown(
    """
    <style>
    :root {
        --bm-navy: #17324D;
        --bm-teal: #0F766E;
        --bm-teal-dark: #0B5F59;
        --bm-sky: #EAF4F7;
        --bm-mint: #EAF7F3;
        --bm-coral: #E66A5C;
        --bm-gold: #C9972B;
        --bm-text: #203040;
        --bm-muted: #667789;
        --bm-border: #DCE6EC;
        --bm-card: #FFFFFF;
        --bm-bg: #F7FAFC;
    }

    /* Main page */
    .stApp {
        background:
            radial-gradient(circle at top right, rgba(15,118,110,0.06), transparent 24rem),
            linear-gradient(180deg, #FBFDFE 0%, var(--bm-bg) 100%);
        color: var(--bm-text);
    }

    .block-container {
        max-width: 1180px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }

    /* Hero */
    .bm-hero {
        padding: 1.55rem 1.75rem;
        border: 1px solid var(--bm-border);
        border-radius: 22px;
        background:
            linear-gradient(135deg, rgba(23,50,77,0.98), rgba(15,118,110,0.94));
        box-shadow: 0 14px 40px rgba(23,50,77,0.14);
        margin-bottom: 1.25rem;
    }

    .bm-hero-kicker {
        display: inline-block;
        font-size: 0.76rem;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        font-weight: 700;
        color: #D9F4EF;
        margin-bottom: 0.45rem;
    }

    .bm-hero-title {
        font-size: clamp(2rem, 4vw, 3.15rem);
        line-height: 1.05;
        font-weight: 800;
        color: #FFFFFF;
        margin: 0;
    }

    .bm-hero-subtitle {
        margin-top: 0.7rem;
        color: #E9F5F3;
        font-size: 1rem;
        max-width: 760px;
    }

    /* Headings */
    h1, h2, h3 {
        color: var(--bm-navy);
        letter-spacing: -0.02em;
    }

    h2, h3 {
        margin-top: 0.7rem;
    }

    /* Tabs */
    button[data-baseweb="tab"] {
        background: transparent;
        border-radius: 12px 12px 0 0;
        padding: 0.65rem 0.9rem;
        font-weight: 650;
        color: var(--bm-muted);
    }

    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--bm-teal);
        background: rgba(15,118,110,0.08);
    }

    div[data-baseweb="tab-highlight"] {
        background-color: var(--bm-teal) !important;
        height: 3px !important;
        border-radius: 3px;
    }

    /* Inputs */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="textarea"] {
        border-radius: 12px !important;
        border-color: var(--bm-border) !important;
        background: rgba(255,255,255,0.94) !important;
    }

    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="textarea"]:focus-within {
        border-color: var(--bm-teal) !important;
        box-shadow: 0 0 0 3px rgba(15,118,110,0.10) !important;
    }

    /* Buttons */
    .stButton > button {
        border: none;
        border-radius: 12px;
        padding: 0.58rem 1.05rem;
        font-weight: 700;
        color: #FFFFFF;
        background: linear-gradient(135deg, var(--bm-teal), var(--bm-teal-dark));
        box-shadow: 0 7px 18px rgba(15,118,110,0.18);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
    }

    .stButton > button:hover {
        color: #FFFFFF;
        border: none;
        transform: translateY(-1px);
        box-shadow: 0 10px 24px rgba(15,118,110,0.24);
    }

    /* Metrics */
    div[data-testid="stMetric"] {
        background: var(--bm-card);
        border: 1px solid var(--bm-border);
        border-radius: 16px;
        padding: 1rem 1.05rem;
        box-shadow: 0 8px 24px rgba(23,50,77,0.06);
        min-height: 108px;
    }

    div[data-testid="stMetricLabel"] {
        color: var(--bm-muted);
        font-weight: 600;
    }

    div[data-testid="stMetricValue"] {
        color: var(--bm-navy);
        font-weight: 800;
    }

    /* Alerts */
    div[data-testid="stAlert"] {
        border-radius: 14px;
        border-width: 1px;
        box-shadow: 0 6px 18px rgba(23,50,77,0.05);
    }

    /* Dataframes */
    div[data-testid="stDataFrame"] {
        border: 1px solid var(--bm-border);
        border-radius: 14px;
        overflow: hidden;
        background: #FFFFFF;
    }

    /* Dividers */
    hr {
        border-color: var(--bm-border) !important;
        margin-top: 1.6rem !important;
        margin-bottom: 1.6rem !important;
    }

    /* Captions / secondary text */
    .stCaptionContainer,
    small {
        color: var(--bm-muted) !important;
    }

    /* Small info card helper */
    .bm-info-card {
        border: 1px solid var(--bm-border);
        border-left: 4px solid var(--bm-teal);
        border-radius: 14px;
        background: rgba(255,255,255,0.88);
        padding: 0.95rem 1.1rem;
        margin: 0.35rem 0 1rem 0;
        box-shadow: 0 6px 18px rgba(23,50,77,0.05);
    }

    .bm-info-card strong {
        color: var(--bm-navy);
    }

    /* Hide Streamlit chrome for a cleaner presentation */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="bm-hero">
        <div class="bm-hero-kicker">AI • Retail Intelligence • MLOps</div>
        <div class="bm-hero-title">Boréal Marché Customer Intelligence</div>
        <div class="bm-hero-subtitle">
            Retention prediction, product recommendations, grounded customer assistance,
            and production monitoring in one bilingual platform.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


language = st.selectbox(
    "Language / Langue",
    ["English", "Français"]
)
TEXT = {
    "English": {
        # Tabs
        "retention": "Retention",
        "recommendations": "Recommendations",
        "assistant": "Assistant",
        "monitoring": "Monitoring",
        "about": "About",
        # Retention
        "retention_title":
            "Customer Retention Prediction",
        "customer_id":
            "Customer ID",
        "predict_retention":
            "Predict retention",
        "original_return_probability":
            "Original return probability",
        "original_at_risk_probability":
            "Original at-risk probability",
        "retention_offer_recommended":
            "Retention offer recommended:",
        "what_if_title":
            "What-if return probability",
        "what_if_caption":
        "Change recency to see how the predicted probability changes.",

        "days_since_last_purchase":
            "Days since last purchase",

        "original_recency":
            "Original recency",

        "what_if_recency":
            "What-if recency",

        "what_if_return_probability":
            "What-if return probability",
            
        # Recommendations
        "recommendations_title":
            "Product Recommendations",
        "basket_product_codes":
            "Basket product codes",
        "current_basket":
            "Current basket:",
        "empty_basket":
            "Your basket is empty.",
        "number_recommendations":
            "Number of recommendations",
        "get_recommendations":
            "Get recommendations",
        "because_you_added":
            "Because you added",
        "confidence":
            "Confidence",
        "lift":
            "Lift",
        "no_recommendations":
            "No recommendations found.",

        # Assistant
        "assistant_title":
            "Customer Assistant",
        "ask_question":
            "Ask a question",
        "provider":
            "Provider",
        "ask":
            "Ask",
        "citations":
            "Citations",
        "assistant_unavailable":
            "Assistant unavailable:",

        # Monitoring
        "monitoring_title":
            "Monitoring Dashboard",
        "automated_alerts":
            "Automated Alerts",
        "no_active_alerts":
            "No active monitoring alerts.",
        "active_alerts":
            "active monitoring alert(s).",
        "total_predictions":
            "Total predictions",
        "average_return_probability":
            "Average return probability",
        "average_at_risk_probability":
            "Average at-risk probability",
        "retention_offer_rate":
            "Retention offer rate",
        "api_performance":
            "API Performance",
        "prediction_drift":
            "Prediction Drift",
        "reference_mean":
            "Reference mean",
        "current_mean":
            "Current mean",
        "prediction_drift_metric":
            "Prediction drift",
        "total_requests":
            "Total requests",
        "average_latency":
            "Average latency",
        "p95_latency":
            "P95 latency",
        "error_rate":
            "Error rate",
        "feature_drift":
            "Feature Drift",
        "recommendation_monitoring":
            "Recommendation Monitoring",
        "recommendation_requests":
            "Recommendation requests",
        "rule_fire_rate":
            "Rule fire rate",
        "avg_recommendations":
            "Avg recommendations",
        "data_quality":
            "Data Quality",
        "missing_value_rate":
            "Missing value rate",
        "out_of_range_rate":
            "Out-of-range rate",

        # About
        "about_title":
            "About Boréal Marché",
        "model":
            "Model",
        "data_provenance":
            "Data provenance",
        "privacy_notice":
            "Customer Privacy and Automated-Decision Notice",
        "privacy_minimization":
            "Privacy and data minimization",
        "human_review":
            "Human review",
        "system_architecture":
            "System Architecture",
        "project_documentation":
            "Project documentation"
    },

    "Français": {
        # Tabs
        "retention": "Rétention",
        "recommendations": "Recommandations",
        "assistant": "Assistant",
        "monitoring": "Surveillance",
        "about": "À propos",

        # Rétention
        "retention_title":
            "Prédiction de la fidélisation client",
        "customer_id":
            "Identifiant du client",
        "predict_retention":
            "Prédire la fidélisation",
        "original_return_probability":
            "Probabilité initiale de retour",
        "original_at_risk_probability":
            "Probabilité initiale de risque",
        "retention_offer_recommended":
            "Offre de fidélisation recommandée :",
        "what_if_title":
            "Probabilité de retour — scénario hypothétique",
        "what_if_caption":
            "Modifiez la récence pour voir comment la probabilité prédite change.",
        "days_since_last_purchase":
            "Jours depuis le dernier achat",
        "original_recency":
            "Récence initiale",
        "what_if_recency":
            "Récence hypothétique",
        "what_if_return_probability":
            "Probabilité de retour hypothétique",

        # Recommandations
        "recommendations_title":
            "Recommandations de produits",
        "basket_product_codes":
            "Codes des produits du panier",
        "current_basket":
            "Panier actuel :",
        "empty_basket":
            "Votre panier est vide.",
        "number_recommendations":
            "Nombre de recommandations",
        "get_recommendations":
            "Obtenir des recommandations",
        "because_you_added":
            "Parce que vous avez ajouté",
        "confidence":
            "Confiance",
        "lift":
            "Lift",
        "no_recommendations":
            "Aucune recommandation trouvée.",

        # Assistant
        "assistant_title":
            "Assistant client",
        "ask_question":
            "Posez une question",
        "provider":
            "Fournisseur",
        "ask":
            "Demander",
        "citations":
            "Sources",
        "assistant_unavailable":
            "Assistant indisponible :",

        # Surveillance
        "monitoring_title":
            "Tableau de bord de surveillance",
        "automated_alerts":
            "Alertes automatisées",
        "no_active_alerts":
            "Aucune alerte de surveillance active.",
        "active_alerts":
            "alerte(s) de surveillance active(s).",
        "total_predictions":
            "Nombre total de prédictions",
        "average_return_probability":
            "Probabilité moyenne de retour",
        "average_at_risk_probability":
            "Probabilité moyenne de risque",
        "retention_offer_rate":
            "Taux d'offres de fidélisation",
        "api_performance":
            "Performance de l'API",
        "prediction_drift":
            "Dérive des prédictions",
        "reference_mean":
            "Moyenne de référence",
        "current_mean":
            "Moyenne actuelle",
        "prediction_drift_metric":
            "Dérive des prédictions",
        "total_requests":
            "Nombre total de requêtes",
        "average_latency":
            "Latence moyenne",
        "p95_latency":
            "Latence P95",
        "error_rate":
            "Taux d'erreur",
        "feature_drift":
            "Dérive des caractéristiques",
        "recommendation_monitoring":
            "Surveillance des recommandations",
        "recommendation_requests":
            "Requêtes de recommandation",
        "rule_fire_rate":
            "Taux d'activation des règles",
        "avg_recommendations":
            "Nombre moyen de recommandations",
        "data_quality":
            "Qualité des données",
        "missing_value_rate":
            "Taux de valeurs manquantes",
        "out_of_range_rate":
            "Taux de valeurs hors plage",

        # À propos
        "about_title":
            "À propos de Boréal Marché",
        "model":
            "Modèle",
        "data_provenance":
            "Provenance des données",
        "privacy_notice":
            "Avis sur la vie privée et les décisions automatisées",
        "privacy_minimization":
            "Vie privée et minimisation des données",
        "human_review":
            "Révision humaine",
        "system_architecture":
            "Architecture du système",
        "project_documentation":
            "Documentation du projet"
    }
}

t = TEXT[language]

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        f"📊 {t['retention']}",
        f"🛍️ {t['recommendations']}",
        f"🤖 {t['assistant']}",
        f"📈 {t['monitoring']}",
        f"ℹ️ {t['about']}"
    ]
)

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

with tab1:
    st.subheader(
        f"🎯 {t['retention_title']}"
    )

    st.markdown(
        """
        <div class="bm-info-card">
            <strong>Retention intelligence:</strong>
            estimate return probability, identify at-risk customers, and explore
            a what-if recency scenario before taking action.
        </div>
        """,
        unsafe_allow_html=True
    )

    customer_id = st.text_input(
        t["customer_id"],
        value="12346"
    )

    if st.button(
        t["predict_retention"],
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
            t["original_return_probability"],
            f"{result['return_probability']:.1%}"
        )

        st.metric(
            t["original_at_risk_probability"],
            f"{result['at_risk_probability']:.1%}"
        )

        st.write(
            t["retention_offer_recommended"],
            result[
                "recommend_retention_offer"
            ]
        )

        st.divider()

        st.subheader(
            t["what_if_title"]
        )

        st.caption(
            t["what_if_caption"]
        )

        what_if_recency = st.slider(
            t["days_since_last_purchase"],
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
                    t["original_recency"],
                    f"{what_if['original_recency']:.0f} days"
                )

            with col2:
                st.metric(
                    t["what_if_recency"],
                    f"{what_if['what_if_recency']:.0f} days"
                )

            probability_delta = (
                what_if["return_probability"]
                - result["return_probability"]
            )

            st.metric(
                t["what_if_return_probability"],
                f"{what_if['return_probability']:.1%}",
                delta=f"{probability_delta:.1%}"
            )

            st.write(
                t["retention_offer_recommended"],
                what_if[
                    "recommend_retention_offer"
                ]
            )

        else:
            st.error(
                what_if_response.text
            )

    st.divider()

    st.subheader(
        f"🔒 {t['privacy_minimization']}"
    )

    if language == "English":
        st.write(
            "Customer information should only be used "
            "for purposes required by the system."
        )

        st.write(
            "Direct customer identifiers are not used "
            "as predictive model features."
        )

        st.write(
            "The project follows data-minimization "
            "principles and avoids exposing unnecessary "
            "personal information."
        )

    else:
        st.write(
            "Les renseignements sur les clients ne doivent "
            "être utilisés qu'aux fins nécessaires au système."
        )

        st.write(
            "Les identifiants directs des clients ne sont pas "
            "utilisés comme caractéristiques prédictives."
        )

        st.write(
            "Le projet respecte les principes de minimisation "
            "des données et évite d'exposer des renseignements "
            "personnels inutiles."
        )

    st.subheader(
        f"👤 {t['human_review']}"
    )

    if language == "English":
        st.write(
            "A retention recommendation does not "
            "automatically trigger an action."
        )

        st.write(
            "A human user reviews the recommendation "
            "before a customer retention action is taken."
        )

        st.write(
            "The assistant can use Rule, OpenAI, "
            "or Ollama providers."
        )

    else:
        st.write(
            "Une recommandation de fidélisation ne déclenche "
            "pas automatiquement une action."
        )

        st.write(
            "Une personne examine la recommandation avant "
            "qu'une action de fidélisation soit appliquée."
        )

        st.write(
            "L'assistant peut utiliser les fournisseurs "
            "Rule, OpenAI ou Ollama."
        )



with tab2:
    st.subheader(
        f"🛒 {t['recommendations_title']}"
    )

    st.markdown(
        """
        <div class="bm-info-card">
            <strong>Basket intelligence:</strong>
            discover products that are frequently purchased together using
            association-rule evidence such as confidence and lift.
        </div>
        """,
        unsafe_allow_html=True
    )

    if "basket_codes" not in st.session_state:
        st.session_state["basket_codes"] = ["22698"]

    basket_text = st.text_input(
        t["basket_product_codes"],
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
            t["current_basket"],
            ", ".join(basket_codes)
        )
    else:
        st.info(
            t["empty_basket"]
        )

    top_k = st.number_input(
        t["number_recommendations"],
        min_value=1,
        max_value=10,
        value=5
    )

    if st.button(
        t["get_recommendations"],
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
                st.markdown(
                    f"""
                    <div class="bm-info-card">
                        <strong>{item['product_code']}</strong>
                        &nbsp;—&nbsp; {item['product_name']}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                because_of = item.get(
                    "because_of"
                )

                if because_of:
                    if isinstance(
                        because_of,
                        list
                    ):
                        because_text = ", ".join(
                            str(product)
                            for product
                            in because_of
                        )
                    else:
                        because_text = str(
                            because_of
                        )

                    st.caption(
                        f"{t['because_you_added']} "
                        f"{because_text}"
                    )

                elif st.session_state[
                    "basket_codes"
                ]:
                    st.caption(
                        f"{t['because_you_added']} "
                        f"{st.session_state['basket_codes'][0]}"
                    )

                st.caption(
                    f"{t['confidence']}: "
                    f"{item['confidence']:.2f} | "
                    f"{t['lift']}: "
                    f"{item['lift']:.2f}"
                )

        else:
            st.info(
                t["no_recommendations"]
            )


with tab3:
    st.subheader(
        f"🤖 {t['assistant_title']}"
    )

    st.markdown(
        """
        <div class="bm-info-card">
            <strong>Grounded customer support:</strong>
            ask policy, retention, product, or recommendation questions using
            Rule, OpenAI, or Ollama providers.
        </div>
        """,
        unsafe_allow_html=True
    )

    default_question = (
        "What is the return policy?"
        if language == "English"
        else
        "Quelle est la politique de retour ?"
    )

    question = st.text_area(
        t["ask_question"],
        value=default_question
    )

    provider = st.selectbox(
        t["provider"],
        [
            "rule",
            "openai",
            "ollama"
        ]
    )

    if st.button(
        t["ask"],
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
                        t["citations"]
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
                f"{t['assistant_unavailable']} "
                f"{error}"
            )

with tab4:
    st.subheader(
        f"📈 {t['monitoring_title']}"
    )

    st.markdown(
        """
        <div class="bm-info-card">
            <strong>Production monitoring:</strong>
            track prediction drift, feature drift, data quality, recommendation
            activity, latency, errors, and automated alerts.
        </div>
        """,
        unsafe_allow_html=True
    )

    try:
        response = requests.get(
            f"{API_URL}/monitoring",
            timeout=60
        )

        if not response.ok:
            st.error(
                "Monitoring service returned an error."
                if language == "English"
                else
                "Le service de surveillance a retourné une erreur."
            )

        else:
            result = response.json()

            # -------------------------------------------------
            # AUTOMATED ALERTS
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["automated_alerts"]
            )

            alert_count = result[
                "alert_count"
            ]

            alerts = result[
                "alerts"
            ]

            if alert_count == 0:
                st.success(
                    t["no_active_alerts"]
                )

            else:
                st.error(
                    f"{alert_count} "
                    f"{t['active_alerts']}"
                )

                for alert in alerts:
                    st.write(
                        f"- {alert}"
                    )

            # -------------------------------------------------
            # PREDICTION SUMMARY
            # -------------------------------------------------

            st.metric(
                t["total_predictions"],
                result["total_predictions"]
            )

            st.metric(
                t["average_return_probability"],
                f"{result['average_return_probability']:.1%}"
            )

            st.metric(
                t["average_at_risk_probability"],
                f"{result['average_at_risk_probability']:.1%}"
            )

            st.metric(
                t["retention_offer_rate"],
                f"{result['retention_offer_rate']:.1%}"
            )

            # -------------------------------------------------
            # API PERFORMANCE
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["api_performance"]
            )

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    t["total_requests"],
                    result["total_requests"]
                )

                st.metric(
                    t["average_latency"],
                    f"{result['average_latency_ms']:.2f} ms"
                )

            with col2:
                st.metric(
                    t["p95_latency"],
                    f"{result['p95_latency_ms']:.2f} ms"
                )

                st.metric(
                    t["error_rate"],
                    f"{result['error_rate']:.1%}"
                )

            # -------------------------------------------------
            # PREDICTION DRIFT
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["prediction_drift"]
            )

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    t["reference_mean"],
                    f"{result['prediction_reference_mean']:.1%}"
                )

                st.metric(
                    t["current_mean"],
                    f"{result['prediction_current_mean']:.1%}"
                )

            with col2:
                st.metric(
                    t["prediction_drift_metric"],
                    f"{result['prediction_drift']:.3f}"
                )

                drift_status = result[
                    "prediction_drift_status"
                ]

                if drift_status == "green":
                    st.success(
                        "Prediction drift: GREEN"
                        if language == "English"
                        else
                        "Dérive des prédictions : VERTE"
                    )

                elif drift_status == "yellow":
                    st.warning(
                        "Prediction drift: YELLOW"
                        if language == "English"
                        else
                        "Dérive des prédictions : JAUNE"
                    )

                else:
                    st.error(
                        "Prediction drift: RED"
                        if language == "English"
                        else
                        "Dérive des prédictions : ROUGE"
                    )

            # -------------------------------------------------
            # FEATURE DRIFT
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["feature_drift"]
            )

            feature_drift_status = result[
                "feature_drift_status"
            ]

            current_rows = result[
                "feature_drift_current_rows"
            ]

            minimum_required = result[
                "feature_drift_minimum_required"
            ]

            if (
                feature_drift_status
                == "insufficient_data"
            ):
                if language == "English":
                    st.warning(
                        f"Feature drift needs more traffic. "
                        f"Current rows: {current_rows} / "
                        f"{minimum_required} required."
                    )

                else:
                    st.warning(
                        f"La surveillance de la dérive des "
                        f"caractéristiques nécessite davantage "
                        f"de trafic. Lignes actuelles : "
                        f"{current_rows} / {minimum_required} requises."
                    )

            else:
                st.success(
                    "Feature drift monitoring is active."
                    if language == "English"
                    else
                    "La surveillance de la dérive des caractéristiques est active."
                )

            feature_results = result[
                "feature_drift_features"
            ]

            if feature_results:
                drift_table = []

                for item in feature_results:
                    status_value = (
                        item["status"].upper()
                    )

                    if language == "Français":
                        status_translation = {
                            "GREEN": "VERT",
                            "YELLOW": "JAUNE",
                            "RED": "ROUGE"
                        }

                        status_value = (
                            status_translation.get(
                                status_value,
                                status_value
                            )
                        )

                    drift_table.append(
                        {
                            (
                                "Feature"
                                if language == "English"
                                else
                                "Caractéristique"
                            ):
                                item["feature"],

                            "PSI":
                                round(
                                    item["psi"],
                                    3
                                ),

                            "KS":
                                round(
                                    item[
                                        "ks_statistic"
                                    ],
                                    3
                                ),

                            (
                                "KS p-value"
                                if language == "English"
                                else
                                "Valeur p KS"
                            ):
                                round(
                                    item[
                                        "ks_pvalue"
                                    ],
                                    4
                                ),

                            (
                                "Status"
                                if language == "English"
                                else
                                "Statut"
                            ):
                                status_value
                        }
                    )

                st.dataframe(
                    drift_table,
                    use_container_width=True,
                    hide_index=True
                )

            # -------------------------------------------------
            # RECOMMENDATION MONITORING
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["recommendation_monitoring"]
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    t["recommendation_requests"],
                    result[
                        "total_recommendation_requests"
                    ]
                )

            with col2:
                st.metric(
                    t["rule_fire_rate"],
                    f"{result['recommendation_rule_fire_rate']:.1%}"
                )

            with col3:
                st.metric(
                    t["avg_recommendations"],
                    f"{result['average_recommendation_count']:.2f}"
                )

            # -------------------------------------------------
            # DATA QUALITY
            # -------------------------------------------------

            st.divider()

            st.subheader(
                t["data_quality"]
            )

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    t["missing_value_rate"],
                    f"{result['data_quality_missing_rate']:.1%}"
                )

            with col2:
                st.metric(
                    t["out_of_range_rate"],
                    f"{result['data_quality_out_of_range_rate']:.1%}"
                )

            quality_status = result[
                "data_quality_status"
            ]

            if quality_status == "green":
                st.success(
                    "Data quality status: GREEN"
                    if language == "English"
                    else "Qualité des données : VERTE"
                )

            elif quality_status == "yellow":
                st.warning(
                    "Data quality status: YELLOW"
                    if language == "English"
                    else "Qualité des données : JAUNE"
                )

            elif quality_status == "insufficient_data":
                st.warning(
                    "Data quality needs more traffic before it can be evaluated."
                    if language == "English"
                    else
                    "La qualité des données nécessite davantage de trafic avant de pouvoir être évaluée."
                )

            else:
                st.error(
                    "Data quality status: RED"
                    if language == "English"
                    else "Qualité des données : ROUGE"
                )


            # -------------------------------------------------
            # OVERALL STATUS
            # -------------------------------------------------

            st.divider()

            status = result[
                "status"
            ]

            if status == "green":
                st.success(
                    "System status: GREEN"
                    if language == "English"
                    else
                    "État du système : VERT"
                )

            elif status == "yellow":
                st.warning(
                    "System status: YELLOW"
                    if language == "English"
                    else
                    "État du système : JAUNE"
                )

            else:
                st.error(
                    "System status: RED"
                    if language == "English"
                    else
                    "État du système : ROUGE"
                )

    except requests.RequestException:
        st.warning(
            "Monitoring API is currently unavailable."
            if language == "English"
            else
            "L'API de surveillance est actuellement indisponible."
        )

with tab5:
    st.subheader(
        f"ℹ️ {t['about_title']}"
    )

    st.markdown(
        """
        <div class="bm-info-card">
            <strong>Transparency & governance:</strong>
            review model performance, data provenance, privacy safeguards,
            human oversight, and system architecture.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.subheader(
        f"🧠 {t['model']}"
    )

    if language == "English":
        st.markdown(
            """
            The retention model is a Gradient Boosting Classifier.

            It estimates the probability that a customer will return and helps identify customers who may need a retention offer.

            Final model performance:

            - PR-AUC: 0.7594
            - ROC-AUC: 0.7800
            - Brier score: 0.2010
            - Business threshold: 0.51
            """
        )

    else:
        st.markdown(
            """
            Le modèle de fidélisation est un classificateur Gradient Boosting.

            Il estime la probabilité qu'un client revienne et aide à identifier les clients qui pourraient nécessiter une offre de fidélisation.

            Performance finale du modèle :

            - PR-AUC : 0.7594
            - ROC-AUC : 0.7800
            - Score de Brier : 0.2010
            - Seuil commercial : 0.51
            """
        )

    st.subheader(
        f"🗂️ {t['data_provenance']}"
    )

    if language == "English":
        st.markdown(
            """
            The project uses the public UCI Online Retail II dataset.

            The dataset was re-skinned as **Boréal Marché** for this educational project.

            The original dataset contains historical retail transactions and is not proprietary Boréal Marché customer data.
            """
        )

    else:
        st.markdown(
            """
            Le projet utilise le jeu de données public UCI Online Retail II.

            Le jeu de données a été adapté sous le nom **Boréal Marché** dans le cadre de ce projet pédagogique.

            Les données d'origine contiennent des transactions historiques de vente au détail et ne constituent pas des données propriétaires de clients de Boréal Marché.
            """
        )

    st.divider()

    st.subheader(
        f"🛡️ {t['privacy_notice']}"
    )

    if language == "English":
        st.info(
            """
            Boréal Marché uses customer purchasing history to estimate the probability that a customer will return.

            The system may use factors such as purchase recency, purchase frequency, spending, order behaviour, and product-category patterns.

            The model provides a recommendation only. It does not make the final customer decision automatically.

            A human reviewer must review important retention actions before they are applied.

            Customers may request information about the personal information used, the main factors involved in the recommendation, and correction of inaccurate information.

            If an important decision were made exclusively by automated processing, the customer would be informed and would have the opportunity to request human review.
            """
        )

    else:
        st.info(
            """
            Boréal Marché utilise l'historique des achats des clients afin d'estimer la probabilité qu'un client effectue un nouvel achat.

            Le système peut utiliser des facteurs comme la récence des achats, la fréquence des achats, les dépenses, le comportement de commande et les catégories de produits.

            Le modèle fournit uniquement une recommandation. Il ne prend pas automatiquement la décision finale concernant le client.

            Une personne doit examiner les actions importantes de fidélisation avant leur application.

            Les clients peuvent demander des renseignements sur les informations personnelles utilisées, les principaux facteurs ayant contribué à la recommandation ainsi que la correction de renseignements inexacts.

            Si une décision importante était fondée exclusivement sur un traitement automatisé, le client en serait informé et aurait la possibilité de demander une révision humaine.
            """
        )

    st.divider()

    st.subheader(
        f"🔒 {t['privacy_minimization']}"
    )

    if language == "English":
        st.markdown(
            """
            Customer information should only be used for purposes required by the system.

            Direct customer identifiers are not used as predictive model features.

            The project follows data-minimization principles and avoids exposing unnecessary personal information.
            """
        )

    else:
        st.markdown(
            """
            Les renseignements sur les clients ne doivent être utilisés qu'aux fins nécessaires au système.

            Les identifiants directs des clients ne sont pas utilisés comme caractéristiques prédictives.

            Le projet respecte les principes de minimisation des données et évite d'exposer des renseignements personnels inutiles.
            """
        )

    st.subheader(
        f"👤 {t['human_review']}"
    )

    if language == "English":
        st.markdown(
            """
            A retention recommendation does not automatically trigger an action.

            A human user reviews the recommendation before a customer retention action is taken.

            The assistant can use Rule, OpenAI, or Ollama providers.
            """
        )

    else:
        st.markdown(
            """
            Une recommandation de fidélisation ne déclenche pas automatiquement une action.

            Une personne examine la recommandation avant qu'une action de fidélisation soit appliquée.

            L'assistant peut utiliser les fournisseurs Rule, OpenAI ou Ollama.
            """
        )

    st.divider()

    st.subheader(
        f"🏗️ {t['system_architecture']}"
    )

    st.graphviz_chart(
        architecture,
        use_container_width=True
    )

    st.divider()

    st.subheader(
        f"📚 {t['project_documentation']}"
    )

    st.markdown(
        """
        - `docs/model_card.md`
        - `docs/data_card.md`
        - `docs/governance.md`
        - `docs/fairness_audit.json`
        """
    )



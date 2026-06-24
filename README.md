# MicroBox 🌍🤖

**MicroBox** é uma simulação de "God Game" e estratégia impulsionada inteiramente por **Inteligência Artificial (LLMs)**. O projeto explora o comportamento emergente de facções virtuais que raciocinam, negociam e batalham por recursos em um ecossistema autônomo, utilizando a arquitetura CrewAI.

## 🚀 Funcionalidades Principais
*   **Agentes Autônomos Cognitivos:** Cada facção (Azul, Vermelha, Verde) possui uma personalidade distinta (Expansão, Comércio, Guerra) processada por IA.
*   **A "Mesa de Deus" (Intervenção NLP):** Um campo de texto onde o usuário age como Deus, digitando intenções abstratas (ex: *"Mandei uma seca para a facção azul"*) que a IA interpreta e converte em lógica matemática estrita no jogo.
*   **Cronista Histórico:** Um agente narrador lê os cálculos matemáticos do turno e escreve uma crônica épica em português.
*   **Interface Streamlit:** Um mapa HTML dinâmico renderizado em 10x10.
*   **Resiliência em Cascata:** Sistema de memória reduzida (Sliding Window) para as IAs e *fallback* contínuo de LLMs (Kimi 2.6 -> GLM -> Nemotron -> Llama 3.3) garantindo que o servidor nunca trave.

## 🛠️ Tecnologias Utilizadas
*   **Python 3.12**
*   **Streamlit** (Front-End)
*   **CrewAI & LangChain** (Orquestração Hierárquica Multiagente)
*   **NVIDIA NIM API** (Inferência LLM de ponta)

## ⚙️ Como Rodar Localmente
1.  Clone o repositório.
2.  Crie e ative um ambiente virtual (`python -m venv venv`).
3.  Instale as dependências.
4.  Configure sua variável de ambiente `NVIDIA_API_KEY`.
5.  Execute `streamlit run app.py` e assista ao mundo tomar vida.

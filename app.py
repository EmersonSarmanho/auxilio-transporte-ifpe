import calendar
import io
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

import streamlit as st
from num2words import num2words
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# ==========================================
# 1. CONFIGURAÇÕES DA COORDENAÇÃO (EDITE AQUI)
# ==========================================
SETOR = "Coordenação do Curso Técnico em Mecatrônica"
CIDADE = "Caruaru - PE"
EMAIL_COORDENADOR = "coordenacao.mecatronica@caruaru.ifpe.edu.br"

PROFESSORES = {
    "Emerson Sarmanho Siqueira": "2976421",
    "Marcus Vinicius Duarte dos Santos": "1199642",
    "Josley Maycon de Sousa Nóbrega": "1072443",
    "Professor(a) 4": "0000004",
    "Professor(a) 5": "0000005",
    "Professor(a) 6": "0000006",
    "Professor(a) 7": "0000007",
}

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
}

# Padrões semanais (0=Seg, 1=Ter, 2=Qua, 3=Qui, 4=Sex, 5=Sáb, 6=Dom)
PADROES_AULA = {
    "Nenhum (marcar manualmente)": [],
    "Segunda, Terça e Quarta": [0, 1, 2],
    "Terça, Quarta e Quinta": [1, 2, 3],
    "Quarta, Quinta e Sexta": [2, 3, 4],
    "Quinta, Sexta e Sábado": [3, 4, 5],
}

# ==========================================
# 2. FERIADOS NACIONAIS + PE + CARUARU (QUALQUER ANO)
# ==========================================
def calcular_pascoa(ano: int) -> date:
    """Algoritmo de Meeus/Jones/Butcher para o Domingo de Páscoa."""
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


def obter_feriados(ano: int) -> dict[date, str]:
    pascoa = calcular_pascoa(ano)
    return {
        # Feriados Nacionais fixos
        date(ano, 1, 1): "Feriado Nacional: Confraternização Universal",
        date(ano, 4, 21): "Feriado Nacional: Tiradentes",
        date(ano, 5, 1): "Feriado Nacional: Dia do Trabalho",
        date(ano, 9, 7): "Feriado Nacional: Independência do Brasil",
        date(ano, 10, 12): "Feriado Nacional: Nossa Senhora Aparecida",
        date(ano, 11, 2): "Feriado Nacional: Finados",
        date(ano, 11, 15): "Feriado Nacional: Proclamação da República",
        date(ano, 11, 20): "Feriado Nacional: Dia Nacional de Zumbi e da Consciência Negra",
        date(ano, 12, 25): "Feriado Nacional: Natal",
        # Feriados Móveis (baseados na Páscoa)
        pascoa - timedelta(days=48): "Ponto Facultativo: Carnaval (Segunda-feira)",
        pascoa - timedelta(days=47): "Ponto Facultativo: Carnaval (Terça-feira)",
        pascoa - timedelta(days=46): "Ponto Facultativo: Quarta-feira de Cinzas",
        pascoa - timedelta(days=2): "Feriado: Sexta-feira da Paixão",
        pascoa + timedelta(days=60): "Feriado Municipal: Corpus Christi",
        # Feriados Regionais (Pernambuco e Caruaru)
        date(ano, 3, 6): "Feriado Estadual (PE): Data Magna de Pernambuco",
        date(ano, 5, 18): "Feriado Municipal (Caruaru): Aniversário da Cidade",
        date(ano, 6, 24): "Feriado Municipal (Caruaru): São João",
    }


# ==========================================
# 3. FUNÇÃO PARA GERAR O PDF NO MODELO IFPE
# ==========================================
def gerar_pdf_declaracao(nome: str, siape: str, mes: int, ano: int, dias_marcados: list[int]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    estilo_cabecalho = ParagraphStyle(
        "Cabecalho", parent=styles["Normal"], fontSize=10, leading=13, alignment=TA_CENTER, fontName="Helvetica-Bold"
    )
    estilo_titulo = ParagraphStyle(
        "Titulo", parent=styles["Normal"], fontSize=11, leading=14, alignment=TA_CENTER, fontName="Helvetica-Bold"
    )
    estilo_subtitulo = ParagraphStyle(
        "Subtitulo", parent=styles["Normal"], fontSize=9.5, leading=12, alignment=TA_CENTER, fontName="Helvetica-Oblique"
    )
    estilo_corpo = ParagraphStyle(
        "Corpo", parent=styles["Normal"], fontSize=10, leading=15, alignment=TA_JUSTIFY, fontName="Helvetica"
    )
    estilo_definicao = ParagraphStyle(
        "Definicao", parent=styles["Normal"], fontSize=9, leading=12, alignment=TA_JUSTIFY, fontName="Helvetica-Oblique"
    )

    elementos = []
    elementos.append(Paragraph("Ministério da Educação", estilo_cabecalho))
    elementos.append(Paragraph("Secretaria de Educação Profissional e Tecnológica", estilo_cabecalho))
    elementos.append(Paragraph("Instituto Federal de Educação, Ciência e Tecnologia de Pernambuco", estilo_cabecalho))
    elementos.append(Paragraph("Reitoria/Reitoria/Diretoria de Gestão de Pessoas", estilo_cabecalho))
    elementos.append(Spacer(1, 0.7 * cm))

    elementos.append(Paragraph("DECLARAÇÃO DE DESLOCAMENTOS MENSAIS", estilo_titulo))
    elementos.append(Paragraph("(Exclusiva para servidores que recebem Auxílio-Transporte)", estilo_subtitulo))
    elementos.append(Spacer(1, 0.6 * cm))

    nome_mes = MESES_PT[mes]
    elementos.append(Paragraph(f"<b>Referente ao mês de:</b> {nome_mes} / {ano}", estilo_corpo))
    elementos.append(Spacer(1, 0.4 * cm))

    total = len(dias_marcados)
    total_extenso = num2words(total, lang="pt_BR")
    texto_principal = (
        f"Eu, <b>{nome}</b>, matrícula SIAPE nº <b>{siape}</b>, lotado(a) no setor <b>{SETOR}</b>, "
        f"declaro, para fins de elaboração do boletim de frequência do setor e em conformidade com a percepção do "
        f"benefício de Auxílio-Transporte, que realizei no mês de referência o total de: "
        f"<b>{total_extenso} ({total})</b> deslocamentos, conforme definição abaixo:"
    )
    elementos.append(Paragraph(texto_principal, estilo_corpo))
    elementos.append(Spacer(1, 0.3 * cm))

    texto_def = (
        "Deslocamento corresponde ao conjunto formado por um trajeto completo de ida e respectivo retorno "
        "(ida + volta), realizado no interesse do serviço público e compatível com o exercício das atividades funcionais."
    )
    tabela_def = Table([[Paragraph(texto_def, estilo_definicao)]], colWidths=[17 * cm])
    tabela_def.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, -1), colors.whitesmoke),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elementos.append(tabela_def)
    elementos.append(Spacer(1, 0.4 * cm))

    elementos.append(
        Paragraph(
            "Declaro, ainda, que no mês informado exerci atividades presenciais nos seguintes dias, "
            "conforme assinalado (X) no quadro abaixo:",
            estilo_corpo,
        )
    )
    elementos.append(Spacer(1, 0.3 * cm))

    linha_dias = [str(d) for d in range(1, 32)]
    linha_marcas = ["X" if d in dias_marcados else "" for d in range(1, 32)]
    col_width = 17 * cm / 31

    tabela_dias = Table([linha_dias, linha_marcas], colWidths=[col_width] * 31)
    tabela_dias.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elementos.append(tabela_dias)
    elementos.append(Spacer(1, 0.5 * cm))

    elementos.append(
        Paragraph(
            "Declaro, ainda, estar ciente de que esta informação será utilizada exclusivamente para fins de "
            "controle interno da frequência e da regularidade do pagamento do auxílio-transporte, conforme previsto "
            "na legislação vigente.",
            estilo_corpo,
        )
    )
    elementos.append(Spacer(1, 1.2 * cm))

    hoje = date.today()
    data_extenso = f"{CIDADE}, {hoje.day} de {MESES_PT[hoje.month].lower()} de {hoje.year}."
    elementos.append(Paragraph(data_extenso, ParagraphStyle("Data", parent=estilo_corpo, alignment=TA_CENTER)))
    elementos.append(Spacer(1, 2.2 * cm))

    elementos.append(Paragraph("_" * 45, ParagraphStyle("Linha", parent=estilo_corpo, alignment=TA_CENTER)))
    elementos.append(Paragraph(f"{nome}<br/>SIAPE: {siape}", ParagraphStyle("Assin", parent=estilo_corpo, alignment=TA_CENTER)))

    doc.build(elementos)
    return buffer.getvalue()


# ==========================================
# 4. INTERFACE WEB (STREAMLIT)
# ==========================================
st.set_page_config(page_title="Auxílio-Transporte - IFPE", page_icon="🚌", layout="centered")

# Cabeçalho com logo do IFPE
col_logo, col_titulo = st.columns([1, 4], vertical_alignment="center")
with col_logo:
    if Path("logo_ifpe.png").exists():
        st.image("logo_ifpe.png", width=120)
with col_titulo:
    st.title("Declaração de Deslocamentos Mensais")
    st.caption(f"{SETOR} — IFPE Campus Caruaru")

# Passo 1: Identificação e Período
col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    professor = st.selectbox("Professor(a)", list(PROFESSORES.keys()))
    siape = PROFESSORES[professor]
with col2:
    mes = st.selectbox("Mês", list(MESES_PT.keys()), format_func=lambda x: MESES_PT[x], index=date.today().month - 1)
with col3:
    ano = st.number_input("Ano", min_value=2025, max_value=2040, value=date.today().year)

feriados_ano = obter_feriados(ano)

# Passo 2: Seleção dos dias da semana do professor
st.subheader("1. Informe seus dias de aula na semana")
padrao = st.selectbox("Dias fixos de aula:", list(PADROES_AULA.keys()), index=1)
weekdays_prof = PADROES_AULA[padrao]

_, num_dias_mes = calendar.monthrange(ano, mes)

dias_automaticos = []
feriados_do_mes = []

for dia in range(1, num_dias_mes + 1):
    data_atual = date(ano, mes, dia)
    if data_atual in feriados_ano:
        feriados_do_mes.append(f"**{dia:02d}/{mes:02d}** — {feriados_ano[data_atual]}")
        continue
    if data_atual.weekday() in weekdays_prof:
        dias_automaticos.append(dia)

if feriados_do_mes:
    st.warning("🚫 **Feriados descontados automaticamente neste mês:**\n\n" + "\n".join(f"- {item}" for item in feriados_do_mes))

# Passo 3: Revisão e ajuste manual
st.subheader("2. Revise os dias (ajuste manualmente se houver férias, recesso ou reposição)")
dias_selecionados = []
cols = st.columns(7)
dias_semana_abrev = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

for dia in range(1, num_dias_mes + 1):
    data_atual = date(ano, mes, dia)
    wd = data_atual.weekday()
    etiqueta = f"{dia:02d} ({dias_semana_abrev[wd]})"
    if data_atual in feriados_ano:
        etiqueta += " 🚫"

    with cols[(dia - 1) % 7]:
        marcado = st.checkbox(
            etiqueta,
            value=(dia in dias_automaticos),
            key=f"dia_{ano}_{mes}_{padrao}_{dia}",
            help=feriados_ano.get(data_atual),
        )
        if marcado:
            dias_selecionados.append(dia)

st.success(f"**Total revisado:** {len(dias_selecionados)} deslocamentos em {MESES_PT[mes]}/{ano}.")

# Passo 4: Gerar PDF, Assinar e Enviar pelo Gmail
st.subheader("3. Baixar, Assinar e Enviar")
nome_arquivo_base = f"deslocamento_{MESES_PT[mes].lower()}_{ano}_{professor.split()[0].lower()}.pdf"
pdf_bytes = gerar_pdf_declaracao(professor, siape, mes, ano, dias_selecionados)

assunto_email = f"Auxílio-Transporte ({MESES_PT[mes]}/{ano}) - {professor}"
corpo_email = (
    f"Olá, Coordenação.\n\n"
    f"Segue em anexo a Declaração de Deslocamentos Mensais referente a {MESES_PT[mes]}/{ano} "
    f"({len(dias_selecionados)} deslocamentos), devidamente assinada.\n\n"
    f"Atenciosamente,\n{professor}\nSIAPE: {siape}"
)
link_gmail = (
    f"https://mail.google.com/mail/?view=cm&fs=1"
    f"&to={quote(EMAIL_COORDENADOR)}"
    f"&su={quote(assunto_email)}"
    f"&body={quote(corpo_email)}"
)

col_btn1, col_btn2, col_btn3 = st.columns(3)
with col_btn1:
    st.download_button(
        label="1️⃣ Baixar PDF",
        data=pdf_bytes,
        file_name=nome_arquivo_base,
        mime="application/pdf",
        use_container_width=True,
    )
with col_btn2:
    st.link_button(
        label="2️⃣ Assinar no Gov.br",
        url="https://assinador.iti.br/",
        use_container_width=True,
    )
with col_btn3:
    st.link_button(
        label="3️⃣ Abrir Gmail",
        url=link_gmail,
        type="primary",
        use_container_width=True,
    )

st.caption("Ao clicar em **Abrir Gmail**, o destinatário, assunto e texto já vêm preenchidos — basta anexar o PDF assinado no Gov.br e enviar.")

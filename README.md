# 📰  ENGENHARIA NEWS - Portal de Notícias Acadêmico

> **Status do Projeto:** 🧪 *Protótipo em Fase de Testes Educacionais e Validação Extensionista*  
> **Finalidade:** Atividade Curricular Extensionista (Horas Extensionistas)

---

## 📌 Sobre o Projeto

O **UMC NEWS / ENGENHARIA NEWS** é um sistema de gerenciamento de conteúdo (CMS) web e portal de notícias desenvolvido em **Python (Flask)**. O projeto foi concebido para atuar como um canal dinâmico de comunicação universitária e comunitária, permitindo a publicação, categorização, busca e disseminação de informações acadêmicas, projetos de pesquisa, avisos institucionais e oportunidades de estágio.

Por se tratar de um projeto de caráter educacional e extensionista, a plataforma serve como laboratório prático para testes de arquitetura de software, integração com banco de dados relacional e implementação de boas práticas de desenvolvimento web.

---

## 🚀 Funcionalidades Principais

* **🔒 Painel Administrativo:**
  * Autenticação e controle de sessão (`session['logado']`).
  * Inclusão, edição e exclusão de notícias.
  * Gerenciamento de destaques e notícias fixadas no topo.
  * Edição de informações da página ("Sobre o Criador", e-mail institucional).

* **📝 Editor de Texto Avançado (WYSIWYG):**
  * Integração com a biblioteca **QuillJS** para formatação rica de conteúdo, alinhamentos, links e suporte a imagens.

* **📸 Galeria de Imagens Multimídia:**
  * Suporte a múltiplos anexos fotográficos por publicação (`relacionamento 1:N`).

* **📊 Analytics e Métricas de Leitura:**
  * Contador global de visualizações da página inicial (*Home Views*).
  * Contador individual de acessos por notícia.
  * Dashboard administrativo visual com gráficos dinâmicos via **Chart.js**.

* **📧 Módulo de Notificação por E-mail:**
  * Cadastro de leitores e leitores interessados na newsletter.
  * Disparo automático de e-mails informativos via protocolo **SMTP (Gmail/SSL)** a cada nova notícia publicada.

* **🔍 Filtros e Busca:**
  * Sistema de busca por palavras-chave no título/conteúdo.
  * Navegação por abas temáticas (Eventos, Avisos, Acadêmico, Estágio, Projetos).

---

## 🛠️ Tecnologias Utilizadas

### **Backend**
* **Python 3.x**
* **Flask** (Micro-framework web)
* **SQLite3** (Banco de dados relacional)

### **Frontend**
* **HTML5 & CSS3** (Layout responsivo com suporte a modo escuro/claro)
* **Bootstrap 5** (Componentes de UI e modal)
* **QuillJS** (Editor de texto rico)
* **Chart.js** (Visualização gráfica de dados)

---

## 🗄️ Estrutura do Banco de Dados (`banco.db`)

| Tabela | Atributos Principais | Descrição |
| :--- | :--- | :--- |
| `noticias` | `id`, `titulo`, `conteudo`, `data`, `fonte`, `autor`, `categoria`, `destaque`, `fixada`, `views`, `created_at` | Armazena o acervo principal de postagens do portal. |
| `imagens` | `id`, `noticia_id`, `arquivo` *(FK -> noticias.id)* | Tabela vinculada para armazenar múltiplos caminhos de imagens por notícia. |
| `config` | `id`, `email`, `criador`, `criadores`, `admin_login`, `admin_senha`, `recovery_key`, `home_views` | Configurações do site, métricas globais e credenciais administrativas. |
| `inscritos` | `id`, `email` *(UNIQUE)*, `created_at` | Base de dados de leitores cadastrados para o boletim de notícias. |

---

## ⚙️ Como Executar o Projeto Localmente

### **Pré-requisitos**
* Python 3.8+ instalado na máquina.
* Gerenciador de pacotes `pip`.

### **Passo a Passo**

1. **Clonar o repositório:**
   ```bash
   git clone [https://github.com/seu-usuario/umc-news.git](https://github.com/seu-usuario/umc-news.git)
   cd umc-news

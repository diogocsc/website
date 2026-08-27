"""UI string translations and language helpers."""

SUPPORTED_LANGS = ('pt', 'en')
DEFAULT_LANG = 'pt'

UI = {
    'pt': {
        'nav.about': 'Sobre',
        'nav.experience': 'Experiência',
        'nav.projects': 'Projetos',
        'nav.skills': 'Competências',
        'nav.services': 'Serviços',
        'nav.contact': 'Contacto',
        'nav.home': 'Início',
        'hero.scroll': 'Scroll',
        'section.experience': 'Experiência',
        'section.projects': 'Projetos',
        'section.skills': 'Competências',
        'section.credentials': 'Certificações & Formação',
        'section.contact': 'Vamos conversar',
        'contact.intro': (
            'Aberto a oportunidades de produto e consultoria, colaborações '
            'e conversas interessantes. Escreve-me — respondo normalmente em 24 horas.'
        ),
        'contact.name': 'Nome',
        'contact.email': 'Email',
        'contact.message': 'Mensagem',
        'contact.name_ph': 'O teu nome',
        'contact.email_ph': 'teu@email.com',
        'contact.message_ph': 'Conta-me sobre o teu projeto ou oportunidade…',
        'contact.submit': 'Enviar mensagem',
        'contact.sending': 'A enviar…',
        'contact.success': '✓ Mensagem enviada — entro em contacto em breve.',
        'contact.error_generic': 'Algo correu mal.',
        'contact.error_recaptcha': 'Por favor completa o reCAPTCHA.',
        'empty.title': 'Ainda sem CV',
        'empty.body': 'Carrega o teu CV no',
        'empty.admin': 'painel de admin',
        'empty.suffix': 'para popular este site.',
        'services.title': 'Serviços',
        'services.subtitle': 'Como posso ajudar',
        'services.overview': 'Visão geral',
        'services.details': 'Em detalhe',
        'services.empty': 'Ainda não há serviços publicados.',
        'services.learn_more': 'Saber mais',
        'services.back_top': 'Voltar ao topo',
    },
    'en': {
        'nav.about': 'About',
        'nav.experience': 'Experience',
        'nav.projects': 'Projects',
        'nav.skills': 'Skills',
        'nav.services': 'Services',
        'nav.contact': 'Let\'s talk',
        'nav.home': 'Home',
        'hero.scroll': 'Scroll',
        'section.experience': 'Experience',
        'section.projects': 'Projects',
        'section.skills': 'Skills',
        'section.credentials': 'Certifications & Education',
        'section.contact': 'Let\'s Talk',
        'contact.intro': (
            'Open to product and consulting opportunities, collaborations, '
            'and interesting conversations. Drop me a line — I typically respond within 24 hours.'
        ),
        'contact.name': 'Name',
        'contact.email': 'Email',
        'contact.message': 'Message',
        'contact.name_ph': 'Your name',
        'contact.email_ph': 'your@email.com',
        'contact.message_ph': 'Tell me about your project or opportunity…',
        'contact.submit': 'Send message',
        'contact.sending': 'Sending…',
        'contact.success': '✓ Message sent — I\'ll be in touch soon.',
        'contact.error_generic': 'Something went wrong.',
        'contact.error_recaptcha': 'Please complete the reCAPTCHA.',
        'empty.title': 'No CV uploaded yet',
        'empty.body': 'Upload your CV via the',
        'empty.admin': 'admin panel',
        'empty.suffix': 'to populate this site.',
        'services.title': 'Services',
        'services.subtitle': 'How I can help',
        'services.overview': 'Overview',
        'services.details': 'In detail',
        'services.empty': 'No services published yet.',
        'services.learn_more': 'Learn more',
        'services.back_top': 'Back to top',
    },
}


def normalize_lang(lang):
    if not lang:
        return DEFAULT_LANG
    lang = lang.lower().strip()[:2]
    return lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def t(lang, key, **kwargs):
    lang = normalize_lang(lang)
    text = UI.get(lang, UI[DEFAULT_LANG]).get(key) or UI[DEFAULT_LANG].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def pick_localized(field, lang):
    """Return localized string from {pt, en} dict or plain string."""
    lang = normalize_lang(lang)
    if isinstance(field, dict):
        return (field.get(lang) or field.get(DEFAULT_LANG) or field.get('en') or '').strip()
    return (field or '').strip()

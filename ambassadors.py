"""Editorial content and image compositions for the 2027 ambassador nations."""
import json
from pathlib import Path

from flask import abort, render_template

from auto_translation import translate_public
from i18n import current_lang
from support_contact import SUPPORT_EMAIL


AMBASSADORS_SLUG = 'embaixadores'
COPY = json.loads((Path(__file__).parent / 'data/ambassadors.json').read_text(encoding='utf-8'))
LANGUAGES = ('pt', 'en', 'fr', 'es')
LABELS = {
    'title': ('Embaixadores', 'Ambassadors', 'Ambassadeurs', 'Embajadores'),
    'nations': ('Nações Embaixadoras', 'Ambassador Nations', 'Nations ambassadrices', 'Naciones embajadoras'),
    'other_nations': ('Outras nações embaixadoras', 'Other ambassador nations',
                      'Autres nations ambassadrices', 'Otras naciones embajadoras'),
    'ticket_link': ('Como obter o bilhete gratuito', 'How to get your free ticket',
                    'Comment obtenir ton billet gratuit', 'Cómo conseguir tu entrada gratuita'),
    'burkina-faso': ('Burkina Faso',) * 4,
    'ireland': ('Irlanda', 'Ireland', 'Irlande', 'Irlanda'),
    'argentina': ('Argentina', 'Argentina', 'Argentine', 'Argentina'),
}
NATIONS = {
    'burkina-faso': {
        'scene': 'burkina-mosque',
        'layers': ('burkina-rider', 'burkina-sankara', 'burkina-stamp'),
        'sections': (
            (2, ('Reinos Mossi e resistência', 'Mossi Kingdoms and resistance',
                 'Royaumes mossis et résistance', 'Reinos mossi y resistencia'), ('burkina-koutou',)),
            (2, ('Um nome próprio', 'A name of its own', 'Un nom à soi', 'Un nombre propio'), ('burkina-tower',)),
            (3, ('Soberania e futuro', 'Sovereignty and the future', 'Souveraineté et avenir', 'Soberanía y futuro'), ()),
        ),
    },
    'ireland': {
        'scene': 'ireland-landscape',
        'layers': ('ireland-figure', 'ireland-map', 'ireland-stamp'),
        'sections': (
            (3, ('Raízes e domínio colonial', 'Roots and colonial rule',
                 'Racines et domination coloniale', 'Raíces y dominio colonial'), ('ireland-booklet',)),
            (2, ('O caminho para a república', 'The road to a republic', 'Vers la république', 'El camino hacia la república'), ()),
            (1, ('O renascimento gaélico', 'The Gaelic revival', 'Le renouveau gaélique', 'El renacimiento gaélico'), ()),
        ),
        'extra': (('A Irlanda e Portugal', 'Ireland and Portugal', 'L’Irlande et le Portugal', 'Irlanda y Portugal'), 'ireland-newgrange'),
    },
    'argentina': {
        'scene': 'argentina-landscape',
        'layers': ('argentina-congress', 'argentina-valle', 'argentina-mothers'),
        'sections': (
            (3, ('Povos e raízes culturais', 'Peoples and cultural roots',
                 'Peuples et racines culturelles', 'Pueblos y raíces culturales'), ()),
            (1, ('Independência e memória', 'Independence and memory',
                 'Indépendance et mémoire', 'Independencia y memoria'), ('argentina-valle',)),
            (2, ('Verdade e justiça', 'Truth and justice', 'Vérité et justice', 'Verdad y justicia'),
             ('argentina-protest', 'argentina-mothers')),
        ),
        'extra': (('Candombe',) * 4, 'argentina-candombe'),
    },
}
IMAGE_LABELS = {
    'burkina-koutou': ('Gravura de Boukary Koutou', 'Engraving of Boukary Koutou',
                      'Gravure de Boukary Koutou', 'Grabado de Boukary Koutou'),
    'burkina-tower': ('Torre de uma mesquita de terra no Sahel', 'Tower of an earthen mosque in the Sahel',
                     'Tour d’une mosquée en terre au Sahel', 'Torre de una mezquita de tierra en el Sahel'),
    'ireland-booklet': ('Capa do folheto Civilian Resistance', 'Cover of the Civilian Resistance booklet',
                        'Couverture du livret Civilian Resistance', 'Portada del folleto Civilian Resistance'),
    'ireland-newgrange': ('Pedra da entrada de Newgrange', 'Newgrange entrance stone',
                          'Pierre d’entrée de Newgrange', 'Piedra de la entrada de Newgrange'),
    'argentina-valle': ('Retrato de María Remedios del Valle', 'Portrait of María Remedios del Valle',
                        'Portrait de María Remedios del Valle', 'Retrato de María Remedios del Valle'),
    'argentina-protest': ('Manifestantes com a mensagem Nunca más dictadura', 'Protesters with the message Nunca más dictadura',
                          'Manifestants portant le message Nunca más dictadura', 'Manifestantes con el mensaje Nunca más dictadura'),
    'argentina-mothers': ('Mãe da Praça de Maio junto a retratos dos desaparecidos', 'Mother of Plaza de Mayo beside portraits of the disappeared',
                          'Mère de la place de Mai près de portraits de disparus', 'Madre de Plaza de Mayo junto a retratos de los desaparecidos'),
    'argentina-candombe': ('Pintura de uma roda de candombe', 'Painting of a candombe gathering',
                           'Peinture d’un rassemblement de candombe', 'Pintura de una rueda de candombe'),
}


def ambassador_label(key):
    return LABELS[key][LANGUAGES.index(current_lang())]


def editorial_text(portuguese, english, french, spanish):
    language = current_lang()
    if language == 'en':
        return english
    fallback = french if language == 'fr' else spanish
    return translate_public(portuguese, legacy=fallback)


def editorial_copy(texts, key):
    versions = [texts[language][key] for language in LANGUAGES]
    if isinstance(versions[0], list):
        return [editorial_text(*line) for line in zip(*versions, strict=True)]
    return editorial_text(*versions)


def translation_sources():
    home = COPY['home']['pt']
    yield home['intro']
    yield home['ticket_title']
    yield from home['ticket_steps']
    for slug, design in NATIONS.items():
        story = COPY['nations'][slug]['pt']
        yield from story['intro']
        yield from story['story']
        if 'quote' in story:
            yield story['quote']
        if 'extra' in design:
            yield story['extra']
            yield design['extra'][0][0]
        for _, heading, _ in design['sections']:
            yield heading[0]
    yield from (label[0] for label in IMAGE_LABELS.values())


def init_ambassadors(main_bp):
    @main_bp.get(f'/pages/{AMBASSADORS_SLUG}')
    def ambassadors():
        return render_template('ambassadors.html', **page_context())

    @main_bp.get(f'/pages/{AMBASSADORS_SLUG}/<nation>')
    def ambassador_country(nation):
        if nation not in NATIONS:
            abort(404)
        design = NATIONS[nation]
        texts = COPY['nations'][nation]
        localized_story = editorial_copy(texts, 'story')
        story_sections = []
        start = 0
        for size, heading, images in design['sections']:
            story_sections.append({'title': editorial_text(*heading),
                                   'paragraphs': localized_story[start:start+size],
                                   'images': images})
            start += size
        extra = None
        if 'extra' in design:
            heading, image = design['extra']
            extra = {'title': editorial_text(*heading),
                     'paragraphs': [editorial_copy(texts, 'extra')],
                     'images': (image,)}
        return render_template('ambassadors.html', **page_context(), nation=nation, design=design,
                               intro=editorial_copy(texts, 'intro'),
                               quote=editorial_copy(texts, 'quote') if 'quote' in texts['pt'] else None,
                               story_sections=story_sections, extra=extra,
                               image_caption=lambda image: editorial_text(*IMAGE_LABELS[image]))


def page_context():
    home = COPY['home']
    return {
        'nations': NATIONS,
        'ticket_email': SUPPORT_EMAIL,
        'home_intro': editorial_copy(home, 'intro'),
        'ticket_title': editorial_copy(home, 'ticket_title'),
        'ticket_steps': editorial_copy(home, 'ticket_steps'),
    }

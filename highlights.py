"""A quiet, dismissible homepage announcement managed by administrators."""
import hashlib
import json
from flask import abort, flash, redirect, render_template, request, url_for
from extensions import db
from models import Setting

DEFAULT = {'enabled':True,'title':'Novidades','text':'Descobre as novidades do HIM Dub Festival.',
           'url':'https://www.youtube.com/watch?v=KIHkW9-NQ-I'}
COPY = {
 'pt':('Novidades','Descobre as novidades do HIM Dub Festival.','Ver novidades','Fechar destaque'),
 'en':('News','Discover the latest from HIM Dub Festival.','See what’s new','Close announcement'),
 'fr':('Actualités','Découvre les nouveautés du HIM Dub Festival.','Voir les nouveautés','Fermer l’annonce'),
 'es':('Novedades','Descubre las novedades del HIM Dub Festival.','Ver novedades','Cerrar anuncio'),
}

def highlight_settings():
    row = db.session.get(Setting,'site_highlight')
    if row:
        try:
            value = json.loads(row.value)
            if isinstance(value,dict):
                return {**DEFAULT,**{key:value[key] for key in DEFAULT if key in value}}
        except (ValueError,TypeError):
            pass
    return dict(DEFAULT)

def public_highlight():
    if request.endpoint != 'main.home':
        return None
    value = highlight_settings()
    if not value['enabled']:
        return None
    from i18n import current_lang
    from auto_translation import translate_public, cached_text
    lang=current_lang(); wording=COPY.get(lang,COPY['en'])
    title = wording[0] if value['title']==DEFAULT['title'] else translate_public(value['title'],lang)
    text = wording[1] if value['text']==DEFAULT['text'] else translate_public(value['text'],lang)
    # A newly edited announcement awaits the existing automatic translation job.
    # Until then keep a short, correctly localised title and the destination link.
    if lang!='pt':
        if value['title']!=DEFAULT['title'] and not cached_text(value['title'],lang):
            title=wording[0]
        if value['text']!=DEFAULT['text'] and not cached_text(value['text'],lang):
            text=''
    version=hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:16]
    return {'title':title,'text':text,'url':value['url'],'label':wording[2],'close':wording[3],
            'version':version}

def init_highlights(bp,admin_required):
    @bp.route('/highlight',methods=['GET','POST'])
    @admin_required
    def highlight_admin():
        from cms import audit, external_url
        value=highlight_settings()
        if request.method=='POST':
            title=request.form.get('title','').strip()
            text=request.form.get('text','').strip()
            target=external_url(request.form.get('url',''))
            if not title or len(title)>100 or len(text)>400 or not target:
                abort(400,description='Indica um título até 100 caracteres, descrição opcional até 400 e uma ligação HTTPS.')
            value={'enabled':request.form.get('enabled')=='on','title':title,'text':text,'url':target}
            row=db.session.get(Setting,'site_highlight') or Setting(key='site_highlight')
            row.value=json.dumps(value,ensure_ascii=False)
            db.session.add(row);audit('highlight_saved','home');db.session.commit()
            flash('Destaque guardado. Os textos personalizados entram na tradução automática do site.','success')
            return redirect(url_for('admin.highlight_admin'))
        return render_template('admin/highlight.html',highlight=value)

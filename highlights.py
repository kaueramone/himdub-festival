"""A quiet, dismissible homepage announcement managed by administrators."""
import hashlib
import json
from urllib.parse import urlsplit, parse_qs
from flask import abort, flash, redirect, render_template, request, url_for
from extensions import db
from models import Setting

DEFAULT = {'enabled':True,'title':'Novidades','text':'Descobre as novidades do HIM Dub Festival.',
           'url':'https://www.youtube.com/watch?v=KIHkW9-NQ-I','image_url':''}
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
    image=value.get('image_url','')
    video=urlsplit(value['url'])
    video_id=video.path.strip('/') if video.hostname=='youtu.be' else parse_qs(video.query).get('v',[''])[0]
    if not image and video.hostname in ('youtu.be','youtube.com','www.youtube.com') and video_id=='KIHkW9-NQ-I':
        image=url_for('static',filename='img/highlight-KIHkW9-NQ-I.webp')
    version=hashlib.sha256((json.dumps(value,sort_keys=True)+'thumbnail-v1').encode()).hexdigest()[:16]
    return {'title':title,'text':text,'url':value['url'],'label':wording[2],'close':wording[3],
            'version':version,'image_url':image}

def init_highlights(bp,admin_required):
    @bp.route('/highlight',methods=['GET','POST'])
    @admin_required
    def highlight_admin():
        from cms import audit, external_url, image_input
        value=highlight_settings()
        if request.method=='POST':
            title=request.form.get('title','').strip()
            text=request.form.get('text','').strip()
            target=external_url(request.form.get('url',''))
            if not title or len(title)>100 or len(text)>400 or not target:
                abort(400,description='Indica um título até 100 caracteres, descrição opcional até 400 e uma ligação HTTPS.')
            image=image_input('image_url','image')
            value={'enabled':request.form.get('enabled')=='on','title':title,'text':text,'url':target,'image_url':image}
            row=db.session.get(Setting,'site_highlight') or Setting(key='site_highlight')
            row.value=json.dumps(value,ensure_ascii=False)
            db.session.add(row);audit('highlight_saved','home');db.session.commit()
            flash('Destaque guardado. Os textos personalizados entram na tradução automática do site.','success')
            return redirect(url_for('admin.highlight_admin'))
        return render_template('admin/highlight.html',highlight=value)

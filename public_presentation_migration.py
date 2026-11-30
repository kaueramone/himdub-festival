"""Idempotent public contact and external gallery migration; no buyer data changes."""
import re
from extensions import db
from models import NativeContent, PageBlock, Product, GalleryAlbum, GalleryImport
from support_contact import public_contact_text

def run():
    for row in NativeContent.query.filter(NativeContent.payload.ilike('%decibelcostume@gmail.com%')):
        row.payload=public_contact_text(row.payload)
    for model,fields in ((PageBlock,('title','text','link_url','link_label')),
                         (Product,('name','description','short_description')),
                         (GalleryAlbum,('title','description'))):
        for field in fields:
            for row in model.query.filter(getattr(model,field).ilike('%decibelcostume@gmail.com%')):
                setattr(row,field,public_contact_text(getattr(row,field)))
    for album in GalleryAlbum.query.filter((GalleryAlbum.event_date.is_(None)) | (GalleryAlbum.event_date=='')):
        match=re.search(r'\b(20\d{2})\b',(album.title or '')+' '+(album.description or ''))
        if match:
            album.event_date=match[1]
        elif (album.photographer or '').strip() in ('@poet.pirate', '@sh1mmer1a'):
            # Both original photographer links were supplied for the 2026 edition.
            album.event_date='2026'
    GalleryImport.query.filter(GalleryImport.status.in_(('pending','running','discovering'))).update(
        {'status':'cancelled','last_error':'A galeria passou a apresentar capas e ligações externas. Os ficheiros existentes foram preservados.'},synchronize_session=False)
    db.session.commit()

"""Piloto de verificacao: somente controles normais, sem teleporte ou invulnerabilidade."""
from games.city_adventure_model import PASSO


def ir(j,x,piso=550,limite=3600):
    for _ in range(limite):
        if j.estado=="RESULTADO":return
        if j.estado=="GAMEOVER":raise AssertionError(("morte",j.periodo,round(j.x),round(j.y)))
        dx=x-j.x
        if abs(dx)<7 and j.no_chao and (abs(j.y+j.altura-piso)<3 or (piso<550 and j.y+j.altura<piso)):return
        eixo=1 if dx>3 else -1 if dx< -3 else 0
        teto=any(r.bottom>j.y-190 and r.top<j.y and r.left<j.x+70 and r.right>j.x-10 for r in j.solidos[1:] if r.y<700)
        robo=any(r.vivo and -15<r.x-j.x<105 and j.rect.bottom>r.rect.top-10 for r in j.robos)
        caixa=any(c.travada and -15<c.x-j.x<70 and j.rect.bottom>c.rect.top for c in j.caixas)
        laser=any(-10<r.x-j.x<100 and j.rect.bottom>r.top-5 for r,_ in j.lasers)
        subir=j.y+j.altura>piso+3 and abs(dx)<235
        recuar=False
        if subir and j.no_chao:
            alvo=next((r for r in j.solidos[1:] if r.top==piso and r.left<=x<r.right),None)
            if alvo is not None and j.x>alvo.left-65 and j.rect.top>=alvo.bottom:
                eixo=-1;recuar=True
        if j.no_chao and not recuar and (subir or caixa or ((robo or laser) and not teto)):
            j.pedir_pulo()
        j.saltar_seguro=(j.periodo==8) or (j.periodo in (6,9,10) and j.y+j.altura>piso+12)
        j.atualizar(PASSO,eixo)
    raise AssertionError(("rota sem conclusao",j.periodo,x,piso,round(j.x),round(j.y),j.no_chao))


def acionar(j):
    if not j.interagir():raise AssertionError(("fora do controle",j.periodo,j.x,j.y))

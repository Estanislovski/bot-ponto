"""Usuário e senha guardados no Gerenciador de Credenciais do Windows (biblioteca keyring)."""
import keyring

SERVICO = "BotPonto"
CHAVES = ["esv_usuario", "esv_senha", "doc_email", "doc_senha"]


def carregar():
    dados = {k: keyring.get_password(SERVICO, k) for k in CHAVES}
    return dados if all(dados.values()) else None


def salvar(dados):
    for k in CHAVES:
        keyring.set_password(SERVICO, k, dados[k])


def apagar():
    for k in CHAVES:
        try:
            keyring.delete_password(SERVICO, k)
        except Exception:
            pass

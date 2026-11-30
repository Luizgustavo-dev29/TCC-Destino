import destino_riasec as destino
import enviar_dados

if __name__ == "__main__":
    dados = destino.main()
    
    try:        
        enviar_dados.enviar_dados(dados)
    except IOError as e:
        print(f"Ocorreu um erro ao tentar salvar o : {e}")
    
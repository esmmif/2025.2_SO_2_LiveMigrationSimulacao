import json
import time
import sys
from hardware import HostFisico
from hipervisor import Hipervisor
from vm import MaquinaVirtual
from migration import GerenciadorMigracao

def executar_caso_de_teste(id_teste, nome_cenario, intensidade_workload, rede_bps):
    print(f"\n{'#'*60}")
    print(f"CASO DE TESTE {id_teste}: {nome_cenario}")
    print(f"Configuração: Workload={intensidade_workload} escritas/ciclo | Rede={rede_bps} pgs/ciclo")
    print(f"{'#'*60}\n")
    sys.stdout.flush()

    # 1. Setup do Ambiente 
    host_a = HostFisico("Host-Origem", tamanho_ram_mb=64)
    host_b = HostFisico("Host-Destino", tamanho_ram_mb=64)
    
    hyp_a = Hipervisor(host_a)
    hyp_b = Hipervisor(host_b)
    
    # VM de 8MB (2048 páginas)
    vm = MaquinaVirtual("App-Server", mem_size_mb=8)
    
    # Inicia no Host A
    hyp_a.registrar_vm(vm, ativo=True)
    
    # Pré-aquecimento da memória
    print("[Setup] Aquecendo memória da VM...")
    vm.executar_workload(intensidade=50, localidade=True)
    
    # 2. Execução da Migração com Parâmetros Específicos
    mgr = GerenciadorMigracao(hyp_a, hyp_b, rede_bps=rede_bps)
    
    def workload_customizado(vm_ref):
        vm_ref.executar_workload(intensidade=intensidade_workload, localidade=True)
    
    # Monkey patch temporário no método de execução para injetar o workload específico deste teste
    # Isso garante que o migration.py use a intensidade definida aqui.
    original_exec = vm.executar_workload
    vm.executar_workload = lambda intensidade=None, localidade=True: original_exec(intensidade_workload, localidade)

    # Executa
    try:
        dados = mgr.migrar(vm)
        dados['cenario'] = nome_cenario
        dados['sucesso'] = True
    except Exception as e:
        dados = {'cenario': nome_cenario, 'sucesso': False, 'erro': str(e)}
        print(f"ERRO: {e}")

    # Validação Pós-Migração
    if vm.hipervisor_atual == hyp_b:
        print(f">> Resultado: VM migrada com sucesso para {hyp_b.host.id_host}")
    else:
        print(f">> Resultado: Falha na migração.")
        
    return dados

def main():
    print(">>> INICIANDO SIMULAÇÃO DE MIGRAÇÃO VIVA <<<\n")
    relatorio_final = []

    # --- TESTE 1: Cenário Ideal (Workload Leve, Rede Rápida) ---
    # Demonstra a convergência rápida e downtime mínimo.
    # Impacto de projeto: Mostra que Pre-Copy é excelente para cargas de leitura intensiva.
    res1 = executar_caso_de_teste(
        id_teste=1, 
        nome_cenario="Workload Leve / Rede Rápida", 
        intensidade_workload=2,  # Poucas escritas
        rede_bps=200             # Rede rápida
    )
    relatorio_final.append(res1)
    
    time.sleep(1)

    # --- TESTE 2: Cenário de Estresse (Workload Pesado, Rede Lenta) ---
    # Demonstra a dificuldade de convergência e aumento do número de iterações.
    # Impacto de projeto: Evidencia que se a taxa de sujeira > vazão da rede, 
    # o algoritmo degrada ou precisa forçar o stop-and-copy.
    res2 = executar_caso_de_teste(
        id_teste=2, 
        nome_cenario="Workload Pesado / Rede Lenta", 
        intensidade_workload=50, # Muitas escritas (Dirty Rate alto)
        rede_bps=50              # Rede lenta
    )
    relatorio_final.append(res2)

    # Geração do Relatório Consolidado
    print(f"\n{'='*60}")
    print("RESUMO DOS RESULTADOS")
    print(f"{'='*60}")
    print(json.dumps(relatorio_final, indent=4))
    
    with open("relatorio_testes.json", "w") as f:
        json.dump(relatorio_final, f, indent=4)
        print("\nArquivo 'relatorio_testes.json' salvo com sucesso.")

if __name__ == "__main__":
    main()
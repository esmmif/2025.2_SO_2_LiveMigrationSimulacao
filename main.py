import json
from hardware import HostFisico
from hipervisor import Hipervisor
from vm import MaquinaVirtual
from migration import GerenciadorMigracao

def main():
    print(">>> SIMULAÇÃO DE LIVE MIGRATION <<<")
    
    # Setup: Hosts com 128MB
    host_a = HostFisico("Host-A", tamanho_ram_mb=128)
    host_b = HostFisico("Host-B", tamanho_ram_mb=128)
    
    hyp_a = Hipervisor(host_a)
    hyp_b = Hipervisor(host_b)
    
    # 16MB = 4096 páginas
    vm_db = MaquinaVirtual("Database-Server", mem_size_mb=16) 
    
    hyp_a.registrar_vm(vm_db)
    
    # Pré-aquecimento
    print("\n[Workload] Aquecendo caches...")
    vm_db.executar_workload(intensidade=100, localidade=True)
        

    # Rede lenta (50 páginas por "tick") vs VM escrevendo rápido
    mgr = GerenciadorMigracao(hyp_a, hyp_b, rede_bps=50)
    
    resultados = mgr.migrar(vm_db)
    
    # Salva métricas
    with open("metricas_migracao.json", "w") as f:
        json.dump(resultados, f, indent=4)

if __name__ == "__main__":
    main()

import time
from hipervisor import Hipervisor

class GerenciadorMigracao:
    def __init__(self, source: Hipervisor, dest: Hipervisor, rede_bps=1000):
        self.source = source
        self.dest = dest
        self.rede_bps = rede_bps 

    def migrar(self, vm):
        print("\n" + "="*60)
        print(f"INICIANDO LIVE MIGRATION: {vm.nome}")
        print(f"Origem: {self.source.host.id_host} | Destino: {self.dest.host.id_host}")
        print("="*60)
        start_time = time.time()
        
        # --- FASE 1: Alocação ---
        print("[Fase 1] Reservando recursos no destino (Handshake)...")
        # O destino prepara as tabelas, mas não executa a VM
        self.dest.registrar_vm(vm, ativo=False) 

        # --- FASE 2: Bulk Copy ---
        print("[Fase 2] Bulk Copy & Ativação do Dirty Tracking...")
        self.source.habilitar_rastreamento_sujeira(vm)
        
        paginas_para_copiar = list(range(vm.total_paginas_virtual))
        self.transferir_paginas(vm, paginas_para_copiar, simular_vm_rodando=True)
        
        # --- FASE 3: Iterative Pre-Copy ---
        iteracao = 1
        max_iteracoes = 10
        limiar = 10 
        
        while iteracao <= max_iteracoes:
            paginas_sujas = self.source.obter_paginas_sujas(vm)
            num_sujas = len(paginas_sujas)
            
            print(f"[Fase 3 - Iter {iteracao}] Páginas modificadas (Dirty): {num_sujas}")
            
            if num_sujas <= limiar:
                print(f"   -> Convergência atingida (<= {limiar}).")
                break
            
            # Reprotege as sujas na origem
            for gpa in paginas_sujas:
                self.source.host.mmu.proteger_pagina(gpa)
                
            self.transferir_paginas(vm, paginas_sujas, simular_vm_rodando=True)
            iteracao += 1

        # --- FASE 4: Stop-and-Copy ---
        print("[Fase 4] Stop-and-Copy (Downtime)...")
        t_pause = time.time()
        
        vm.hipervisor_atual = None # Desliga da Origem (Freeze)
        
        ultimas_sujas = self.source.obter_paginas_sujas(vm)
        print(f"   -> Enviando últimas {len(ultimas_sujas)} páginas.")
        self.transferir_paginas(vm, ultimas_sujas, simular_vm_rodando=False)
        
        # Switch-over: Destino assume
        vm.hipervisor_atual = self.dest 
        print(f"   -> VM retomada no {self.dest.host.id_host}.")
        
        t_resume = time.time()
        downtime = (t_resume - t_pause) * 1000
        
        self.source.destruir_vm(vm)
        
        print("\n" + "="*60)
        print(f"MIGRAÇÃO FINALIZADA. Downtime: {downtime:.2f}ms. Iterações: {iteracao}")
        print("="*60)
        
        return {"downtime": downtime, "iteracoes": iteracao}

    def transferir_paginas(self, vm, lista_gpas, simular_vm_rodando=False):
        count = 0
        for gpa in lista_gpas:
            # 1. ORQUESTRADOR LÊ DA ORIGEM (Simula leitura de buffer de rede na saída)
            conteudo = self.source.ler_memoria_vm(vm, gpa)
            
            # 2. ORQUESTRADOR ENVIA PARA O DESTINO (Simula transmissão TCP/IP)
            self.dest.receber_pagina_via_rede(vm.nome, gpa, conteudo)
            
            count += 1
            # Simula largura de banda da rede
            if count % self.rede_bps == 0:
                time.sleep(0.01) 
                if simular_vm_rodando:
                    # Origem continua executando enquanto dados trafegam
                    vm.executar_workload(intensidade=10, localidade=True)
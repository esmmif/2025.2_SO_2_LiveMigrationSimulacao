import random
from hardware import TAMANHO_PAGINA

class MaquinaVirtual:
    def __init__(self, nome, mem_size_mb):
        self.nome = nome
        self.total_paginas_virtual = (mem_size_mb * 1024 * 1024) // TAMANHO_PAGINA
        self.registradores = {"PC": 0, "SP": 0, "AX": 0} # Estado da CPU
        self.hipervisor_atual = None # Referência ao VMM que controla esta VM
        
   
        print(f"[VM] {self.nome} criada. Memória: {mem_size_mb} MB ({self.total_paginas_virtual} páginas).")

    def executar_workload(self, intensidade, localidade):
        """
        Simula a VM rodando e modificando memória.
        Isso é chamado pelo loop de simulação.
        """
        if not self.hipervisor_atual:
            return

        # Simula processos escrevendo na memória (Dirtying pages)
        num_escritas = intensidade
        
        base_address = 0
        if localidade:
            # Alta localidade: concentra escritas em uma região
            base_address = random.randint(0, self.total_paginas_virtual - 100)
            
        for _ in range(num_escritas):
            if localidade:
                gpa = random.randint(base_address, base_address + 50)
            else:
                gpa = random.randint(0, self.total_paginas_virtual - 1)
                
            gpa = max(0, min(gpa, self.total_paginas_virtual - 1))
            
            # A VM tenta escrever. Isso passa pelo Hipervisor -> MMU
            # Escreve um valor aleatório para simular dados
            self.hipervisor_atual.escrever_memoria_vm(self, gpa, random.randint(1, 255))
# VMM - Virtual Machine Monitor

from hardware import HostFisico

class Hipervisor:
    def __init__(self, host_fisico: HostFisico):
        self.host = host_fisico
        self.host.mmu.set_trap_handler(self.handle_write_protection_fault)
        self.vms = {} 
        self.bitmap_dirty_pages = {} 
        self.mapeamento_gpa_hpa = {} 

    def registrar_vm(self, vm, ativo=True):
        """
        Registra a VM no hipervisor.
        :param ativo: Se True, define este hipervisor como o controlador atual da VM.
                      Se False, apenas aloca recursos (usado pelo host de destino na migração).
        """
        tipo = "ATIVO" if ativo else "PASSIVO (Reserva)"
        print(f"[Hipervisor @ {self.host.id_host}] Registrando VM {vm.nome} [{tipo}]...")
        
        self.vms[vm.nome] = vm
        
        #  Só assume o controle se for o host ativo
        if ativo:
            vm.hipervisor_atual = self
            
        self.bitmap_dirty_pages[vm.nome] = set()
        self.mapeamento_gpa_hpa[vm.nome] = {}

        # Alocação de memória física (Paginação)
        for gpa in range(vm.total_paginas_virtual):
            hpa = self.host.alocar_pagina_fisica()
            self.mapeamento_gpa_hpa[vm.nome][gpa] = hpa
            self.host.mmu.mapear_pagina(gpa, hpa)
            self.host.ram[hpa] = 0

    def destruir_vm(self, vm):
        if vm.nome in self.vms:
            mapeamento = self.mapeamento_gpa_hpa[vm.nome]
            for hpa in mapeamento.values():
                self.host.liberar_pagina_fisica(hpa)
            
            del self.vms[vm.nome]
            del self.mapeamento_gpa_hpa[vm.nome]
            del self.bitmap_dirty_pages[vm.nome]
            print(f"[Hipervisor @ {self.host.id_host}] VM {vm.nome} removida.")

    def ler_memoria_vm(self, vm, gpa):
        if vm.nome not in self.mapeamento_gpa_hpa: return 0
        hpa = self.mapeamento_gpa_hpa[vm.nome][gpa]
        self.host.mmu.mapear_pagina(gpa, hpa)
        return self.host.mmu.ler(gpa)

    def escrever_memoria_vm(self, vm, gpa, valor):
        if vm.nome not in self.mapeamento_gpa_hpa: return
        hpa = self.mapeamento_gpa_hpa[vm.nome][gpa]
        self.host.mmu.mapear_pagina(gpa, hpa)
        # Tenta escrever (pode gerar Trap se estiver protegido)
        self.host.mmu.escrever(gpa, valor)

    def handle_write_protection_fault(self, gpa):
        # Callback executado pelo Hardware quando há escrita em página protegida
        vm_nome = list(self.vms.keys())[0] # Simplificação para simulação
        
        # 1. Registra no Bitmap (Dirty Bit)
        self.bitmap_dirty_pages[vm_nome].add(gpa)
        
        # 2. Desprotege no hardware para permitir a escrita continuar
        self.host.mmu.desproteger_pagina(gpa)

    def habilitar_rastreamento_sujeira(self, vm):
        print(f"[Hipervisor @ {self.host.id_host}] ATIVANDO Dirty Tracking (Write-Protect) na VM {vm.nome}.")
        self.bitmap_dirty_pages[vm.nome] = set()
        for gpa in range(vm.total_paginas_virtual):
            self.host.mmu.proteger_pagina(gpa)

    def obter_paginas_sujas(self, vm):
        sujas = list(self.bitmap_dirty_pages[vm.nome])
        self.bitmap_dirty_pages[vm.nome] = set()
        return sujas
    
    def receber_pagina_via_rede(self, vm_nome, gpa, conteudo):
        """
        Simula a recepção de um pacote de rede contendo uma página de memória vinda de outro host.
        """
        # 1. Verifica se a VM existe e tem memória alocada neste host
        if vm_nome not in self.mapeamento_gpa_hpa:
            raise Exception(f"[Erro Rede] VM {vm_nome} não está registrada no Host {self.host.id_host}.")
        
        # 2. Traduz o endereço do Hóspede (GPA) para o endereço Físico DESTE Host (HPA)
        hpa = self.mapeamento_gpa_hpa[vm_nome].get(gpa)
        
        if hpa is None:
            raise Exception(f"[Erro Rede] GPA {gpa} inválido para VM {vm_nome}.")

        # 3. O Hipervisor escreve na memória física local (sem passar pela MMU da VM, acesso direto DMA/Kernel)
        self.host.ram[hpa] = conteudo
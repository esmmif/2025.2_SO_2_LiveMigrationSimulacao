# Simulação de Hardware Físico e MMU

TAMANHO_PAGINA = 4096  

class MMU_Fisica:
    """
    Simula a Unidade de Gerenciamento de Memória.
    Suporta tradução de endereços e proteção de escrita para rastreamento de dirty pages.
    """
    def __init__(self, ram_fisica):
        self.ram_fisica = ram_fisica
        self.tabela_paginas = {}  # Mapeia GPA (Guest Physical Address) -> HPA (Host Physical Address)
        self.paginas_protegidas = set() # Conjunto de GPAs marcados como Read-Only (Write-Protected)
        self.trap_handler = None # Função de callback do Hipervisor

    def set_trap_handler(self, handler):
        self.trap_handler = handler

    def mapear_pagina(self, gpa, hpa):
        self.tabela_paginas[gpa] = hpa

    def proteger_pagina(self, gpa):
        """Marca uma página como somente leitura (para detecção de escrita)."""
        self.paginas_protegidas.add(gpa)

    def desproteger_pagina(self, gpa):
        """Permite escrita novamente na página."""
        if gpa in self.paginas_protegidas:
            self.paginas_protegidas.remove(gpa)

    def ler(self, gpa):
        if gpa not in self.tabela_paginas:
            raise Exception(f"[MMU] Page Fault: Endereço {gpa} não mapeado.")
        hpa = self.tabela_paginas[gpa]
        return self.ram_fisica[hpa]

    def escrever(self, gpa, valor):
        """
        Tenta escrever na memória. Se a página estiver protegida, gera um TRAP
        para o Hipervisor antes de permitir a escrita.
        """
        if gpa not in self.tabela_paginas:
            raise Exception(f"[MMU] Page Fault: Endereço {gpa} não mapeado.")

        if gpa in self.paginas_protegidas:
            # SIMULAÇÃO DE HARDWARE TRAP:
            # O hardware pausa a execução e chama o kernel/hipervisor.
            if self.trap_handler:
                # O Hipervisor deve lidar com a falha (marcar dirty e desproteger)
                self.trap_handler(gpa)
            else:
                raise Exception(f"[MMU] Protection Fault: Escrita em página protegida {gpa}")
        
        # Após tratar o trap (ou se não houver proteção), realiza a escrita física
        hpa = self.tabela_paginas[gpa]
        self.ram_fisica[hpa] = valor

class HostFisico:
    def __init__(self, id_host, tamanho_ram_mb):
        self.id_host = id_host
        self.total_paginas = (tamanho_ram_mb * 1024 * 1024) // TAMANHO_PAGINA

        # RAM Física é um array de inteiros simulando bytes/words
        self.ram = [0] * self.total_paginas 
        self.mmu = MMU_Fisica(self.ram)
        self.bitmap_alocacao = [False] * self.total_paginas
        print(f"[Hardware] Host {self.id_host} iniciado. Total Páginas: {self.total_paginas}")

    def alocar_pagina_fisica(self):
        """Busca um frame livre na RAM física (first fit)."""
        for i in range(len(self.bitmap_alocacao)):
            if not self.bitmap_alocacao[i]:
                self.bitmap_alocacao[i] = True
                return i # Retorna o HPA (Host Page Address/Index)
        raise MemoryError(f"Host {self.id_host} sem memória física disponível!")

    def liberar_pagina_fisica(self, hpa):
        if 0 <= hpa < len(self.bitmap_alocacao):
            self.bitmap_alocacao[hpa] = False
            self.ram[hpa] = 0
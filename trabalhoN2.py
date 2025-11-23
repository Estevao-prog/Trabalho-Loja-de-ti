import sqlite3
import uuid
import datetime

# criação da conecção com o banco de dados.
conn = sqlite3.connect("loja_ti.db")
cursor = conn.cursor()

# Criação das tabelas do banco de dados.
cursor.execute("""
CREATE TABLE IF NOT EXISTS computadores (
    codigo TEXT PRIMARY KEY,
    cliente TEXT NOT NULL,
    problema TEXT,
    valor_estimado REAL DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS servicos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_pc TEXT NOT NULL,
    descricao TEXT NOT NULL,
    valor REAL NOT NULL,
    FOREIGN KEY (codigo_pc) REFERENCES computadores(codigo)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS notas_fiscais (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo_pc TEXT NOT NULL,
    cliente TEXT NOT NULL,
    valor_total REAL NOT NULL,
    data TEXT NOT NULL,
    status TEXT DEFAULT 'PENDENTE',
    FOREIGN KEY (codigo_pc) REFERENCES computadores(codigo)
)
""")
conn.commit()


# Funções da loja
def cadastrar_pc():
    nome_cliente = input("Digite o nome do cliente: ")
    codigo = str(uuid.uuid4())[:8]
    cursor.execute("INSERT INTO computadores (codigo, cliente) VALUES (?, ?)",
                   (codigo, nome_cliente))
    conn.commit()
    print(f"\n Cliente cadastrado! Código do computador: {codigo}\n")


def listar_computadores():
    cursor.execute("SELECT codigo, cliente, problema FROM computadores")
    pcs = cursor.fetchall()
    print("\n--- Lista de Computadores ---")
    if pcs:
        for codigo, cliente, problema in pcs:
            problema_txt = problema if problema else "Problema não registrado"
            print(f"Código: {codigo} | Cliente: {cliente} | {problema_txt}")
    else:
        print("Nenhum computador cadastrado.\n")


def acessar_computador():
    codigo = input("Digite o código do computador: ")
    cursor.execute("SELECT cliente, problema, valor_estimado FROM computadores WHERE codigo = ?", (codigo,))
    dados_pc = cursor.fetchone()

    if dados_pc:
        cliente, problema, valor_total = dados_pc
        print(f"\n--- Acesso ao computador de {cliente} ---")
        print(f"Problema atual: {problema if problema else 'Não registrado'}")
        print(f"Valor estimado atual: R${valor_total:.2f}")

        while True:
            print("\n1 - Registrar/Alterar problema")
            print("2 - Adicionar serviço/peça")
            print("3 - Cobrar serviço (gerar nota fiscal)")
            print("4 - Deletar computador (pago ou desistência)")
            print("5 - Voltar")
            opcao = input("Escolha uma opção: ")

            if opcao == "1":
                novo_problema = input("Digite o problema do computador: ")
                cursor.execute("UPDATE computadores SET problema = ? WHERE codigo = ?", (novo_problema, codigo))
                conn.commit()
                print("Problema atualizado com sucesso!")

            elif opcao == "2":
                descricao = input("Digite o serviço/peça necessária: ")
                valor = float(input("Digite o valor do produto (R$): "))
                cursor.execute("INSERT INTO servicos (codigo_pc, descricao, valor) VALUES (?, ?, ?)",
                               (codigo, descricao, valor))
                cursor.execute("UPDATE computadores SET valor_estimado = valor_estimado + ? WHERE codigo = ?",
                               (valor, codigo))
                conn.commit()
                print(f"Serviço '{descricao}' adicionado com valor R${valor:.2f}")

            elif opcao == "3":
                # Cobrança
                cursor.execute("SELECT valor_estimado FROM computadores WHERE codigo = ?", (codigo,))
                valor_total = cursor.fetchone()[0]
                data = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
                cursor.execute("INSERT INTO notas_fiscais (codigo_pc, cliente, valor_total, data, status) VALUES (?, ?, ?, ?, ?)",
                               (codigo, cliente, valor_total, data, "PENDENTE"))
                conn.commit()
                print("\n--- Nota Fiscal (PENDENTE) ---")
                print(f"Cliente: {cliente}")
                print(f"Código do computador: {codigo}")
                print(f"Valor total: R${valor_total:.2f}")
                print(f"Data: {data}")
                print(f"Status: PENDENTE")
                print("-----------------------------\n")

            elif opcao == "4":
                cursor.execute("DELETE FROM servicos WHERE codigo_pc = ?", (codigo,))
                cursor.execute("DELETE FROM computadores WHERE codigo = ?", (codigo,))
                conn.commit()
                print("Computador removido do sistema.")
                break

            elif opcao == "5":
                break
            else:
                print("Opção inválida.")
    else:
        print("Código inválido.")


def listar_notas_pendentes():
    cursor.execute("SELECT id, cliente, valor_total, data, codigo_pc FROM notas_fiscais WHERE status = 'PENDENTE'")
    notas = cursor.fetchall()
    print("\n--- Notas Fiscais Pendentes ---")
    if notas:
        for id_nf, cliente, valor, data, codigo in notas:
            print(f"ID: {id_nf} | Cliente: {cliente} | Valor: R${valor:.2f} | Data: {data} | Código: {codigo}")
    else:
        print("Nenhuma nota fiscal pendente.\n")



def marcar_nota_como_paga():
    id_nf = input("Digite o ID da nota fiscal: ")
    # verificar se o id é existente.
    cursor.execute("SELECT id, status FROM notas_fiscais WHERE id = ?", (id_nf,))
    nota = cursor.fetchone()

    if nota:
        id_existente, status = nota
        if status == "PENDENTE":
            # marcar como pago e remover do banco de dados.
            cursor.execute("DELETE FROM notas_fiscais WHERE id = ?", (id_nf,))
            conn.commit()
            print("Nota fiscal marcada como PAGA\n")
        else:
            print("Esta nota fiscal já foi paga anteriormente.\n")
    else:
        print("Nota fiscal inexistente.\n")


# Funções do cliente
def consultar_cliente(codigo):
    cursor.execute("SELECT cliente, problema, valor_estimado FROM computadores WHERE codigo = ?", (codigo,))
    dados_pc = cursor.fetchone()

    if dados_pc:
        cliente, problema, valor_total = dados_pc
        print("\n--- Consulta do Cliente ---")
        print(f"Cliente: {cliente}")
        print(f"Problema informado: {problema if problema else 'Ainda não registrado'}")
        print("Necessário para arrumar:")
        cursor.execute("SELECT descricao, valor FROM servicos WHERE codigo_pc = ?", (codigo,))
        servicos = cursor.fetchall()
        for desc, val in servicos:
            print(f" - {desc} (R${val:.2f})")
        print(f"Valor dos serviços/produtos no total: R${valor_total:.2f}")

        # verificar se tem uma nota fiscal
        cursor.execute("SELECT valor_total, data, status FROM notas_fiscais WHERE codigo_pc = ?", (codigo,))
        nota = cursor.fetchone()
        if nota:
            print("\n--- Nota Fiscal ---")
            print(f"Valor final: R${nota[0]:.2f}")
            print(f"Data: {nota[1]}")
            print(f"Status: {nota[2]}")
        print()
    else:
        print("\nCódigo inválido.\n")


# Menus
def menu_loja():
    while True:
        print("\n===== Menu da Loja =====")
        print("1 - Cadastrar cliente/PC")
        print("2 - Listar computadores")
        print("3 - Acessar computador")
        print("4 - Ver notas fiscais pendentes")
        print("5 - Marcar nota como paga")
        print("6 - Sair")
        opcao = input("Escolha uma opção: ")

        if opcao == "1":
            cadastrar_pc()
        elif opcao == "2":
            listar_computadores()
        elif opcao == "3":
            acessar_computador()
        elif opcao == "4":
            listar_notas_pendentes()
        elif opcao == "5":
            marcar_nota_como_paga()
        elif opcao == "6":
            print("Encerrando acesso da loja...\n")
            break
        else:
            print("Opção inválida.\n")


def menu_cliente():
    codigo = input("Digite o código do computador: ")
    consultar_cliente(codigo)


# Sistema de Login
def login():
    while True:
        print("\n===== Sistema de Login =====")
        print("1 - Loja (funcionários)")
        print("2 - Cliente")
        print("3 - Sair")
        opcao = input("Escolha uma opção: ")

        if opcao == "1":
            senha = input("Digite a senha da loja: ")
            if senha == "admin123":  # Senha fixa.
                print("\nLogin da loja realizado com sucesso!\n")
                menu_loja()
            else:
                print("Senha incorreta!\n")

        elif opcao == "2":
            print("\n Acesso do cliente\n")
            menu_cliente()

        elif opcao == "3":
            print("Encerrando sistema... Até logo!")
            break
        else:
            print("Opção inválida.\n")


if __name__ == "__main__":
    login()

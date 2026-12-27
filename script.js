const elementos = {
    busca: document.getElementById("busca-jogador"),
    listaTimes: document.getElementById("lista-times"),
    limparTimes: document.getElementById("limpar-times"),

    seletorJogador: document.getElementById("seletor-jogador"),
    adicionarJogador: document.getElementById("adicionar-jogador"),
    jogadoresSelecionados: document.getElementById(
        "jogadores-selecionados"
    ),
    limparJogadores: document.getElementById("limpar-jogadores"),

    quantidadeSelecionados: document.getElementById(
        "quantidade-selecionados"
    ),

    mostrarTodos: document.getElementById("mostrar-todos"),
    mostrarSelecionados: document.getElementById(
        "mostrar-selecionados"
    ),
    limparTudo: document.getElementById("limpar-tudo"),

    lista: document.getElementById("lista-jogadores"),
    status: document.getElementById("status-texto"),
    total: document.getElementById("total-jogadores"),
    semResultados: document.getElementById("sem-resultados"),
    template: document.getElementById("template-jogador")
};


let jogadores = [];
let idsJogadores = {};
let mediasTemporada = new Map(); // NBA_MEDIAS_V1


/* ==================================================
   NOMES COMPLETOS DOS TIMES
================================================== */

const nomesTimes = {
    ATL: "Atlanta Hawks",
    BOS: "Boston Celtics",
    BRK: "Brooklyn Nets",
    CHI: "Chicago Bulls",
    CHO: "Charlotte Hornets",
    CLE: "Cleveland Cavaliers",
    DAL: "Dallas Mavericks",
    DEN: "Denver Nuggets",
    DET: "Detroit Pistons",
    GSW: "Golden State Warriors",
    HOU: "Houston Rockets",
    IND: "Indiana Pacers",
    LAC: "LA Clippers",
    LAL: "Los Angeles Lakers",
    MEM: "Memphis Grizzlies",
    MIA: "Miami Heat",
    MIL: "Milwaukee Bucks",
    MIN: "Minnesota Timberwolves",
    NOP: "New Orleans Pelicans",
    NYK: "New York Knicks",
    OKC: "Oklahoma City Thunder",
    ORL: "Orlando Magic",
    PHI: "Philadelphia 76ers",
    PHO: "Phoenix Suns",
    POR: "Portland Trail Blazers",
    SAC: "Sacramento Kings",
    SAS: "San Antonio Spurs",
    TOR: "Toronto Raptors",
    UTA: "Utah Jazz",
    WAS: "Washington Wizards"
};


const estado = {
    timesSelecionados: new Set(),
    jogadoresSelecionados: new Set(),
    modoExibicao: "filtrados",
    somenteParticipantes: true
};


document.addEventListener("DOMContentLoaded", iniciar);


/* ==================================================
   INICIALIZAÇÃO
================================================== */

async function iniciar() {
    configurarEventos();
    configurarFiltroParticipacao();
    await carregarDados();
}


/* ==================================================
   CARREGAMENTO DOS DADOS
================================================== */

async function carregarDados() {

    atualizarStatus("Carregando jogadores...");

    try {

        const [
            respostaCSV,
            respostaIDs
        ] = await Promise.all([
            fetch("./dados.csv", {
                cache: "no-store"
            }),

            fetch("./jogadores.json", {
                cache: "no-store"
            })
        ]);


        if (!respostaCSV.ok) {
            throw new Error(
                `Erro ao carregar dados.csv: ${respostaCSV.status}`
            );
        }


        if (respostaIDs.ok) {

            try {

                idsJogadores =
                    await respostaIDs.json();

            } catch (erroJSON) {

                console.warn(
                    "jogadores.json inválido. As siglas serão mantidas.",
                    erroJSON
                );

                idsJogadores = {};
            }

        } else {

            console.warn(
                "jogadores.json não encontrado. As siglas serão mantidas."
            );

            idsJogadores = {};
        }


        const texto =
            await respostaCSV.text();


        const separador =
            detectarSeparador(texto);


        const linhas =
            parseCSV(
                texto,
                separador
            );


        if (linhas.length < 2) {

            throw new Error(
                "dados.csv não possui registros."
            );
        }


        jogadores =
            agruparJogadores(linhas);


        if (jogadores.length === 0) {

            throw new Error(
                "Nenhum jogador pôde ser criado a partir do CSV."
            );
        }


        await carregarMediasTemporada();
        criarOpcoesTimes();
        preencherSeletorJogadores();
        atualizarTodaInterface();

    } catch (erro) {

        console.error(
            "Erro ao carregar dados:",
            erro
        );

        jogadores = [];

        elementos.lista.innerHTML = "";
        elementos.total.textContent = "0";
        elementos.semResultados.hidden = false;

        atualizarStatus(
            "Não foi possível carregar os dados dos jogadores."
        );
    }
}


/* ==================================================
   DETECÇÃO DO SEPARADOR
================================================== */

function detectarSeparador(texto) {

    const primeiraLinha =
        texto.split(/\r?\n/)[0] || "";


    const quantidadePontoVirgula =
        (
            primeiraLinha.match(/;/g) ||
            []
        ).length;


    const quantidadeVirgula =
        (
            primeiraLinha.match(/,/g) ||
            []
        ).length;


    return (
        quantidadePontoVirgula >
        quantidadeVirgula
    )
        ? ";"
        : ",";
}


/* ==================================================
   LEITOR CSV
================================================== */

function parseCSV(
    texto,
    separador
) {

    const linhas = [];

    let linha = [];
    let campo = "";
    let dentroAspas = false;


    for (
        let i = 0;
        i < texto.length;
        i++
    ) {

        const caractere =
            texto[i];


        if (caractere === '"') {

            if (
                dentroAspas &&
                texto[i + 1] === '"'
            ) {

                campo += '"';
                i++;

            } else {

                dentroAspas =
                    !dentroAspas;
            }

        } else if (
            caractere === separador &&
            !dentroAspas
        ) {

            linha.push(campo);
            campo = "";

        } else if (
            (
                caractere === "\n" ||
                caractere === "\r"
            ) &&
            !dentroAspas
        ) {

            if (
                caractere === "\r" &&
                texto[i + 1] === "\n"
            ) {
                i++;
            }


            linha.push(campo);


            if (
                linha.some(
                    valor =>
                        String(valor)
                            .trim() !== ""
                )
            ) {

                linhas.push(linha);
            }


            linha = [];
            campo = "";

        } else {

            campo += caractere;
        }
    }


    if (
        campo.length > 0 ||
        linha.length > 0
    ) {

        linha.push(campo);


        if (
            linha.some(
                valor =>
                    String(valor)
                        .trim() !== ""
            )
        ) {

            linhas.push(linha);
        }
    }


    return linhas;
}


/* ==================================================
   AGRUPAMENTO DOS JOGADORES
================================================== */

function agruparJogadores(linhas) {

    const cabecalhos =
        linhas[0].map(
            cabecalho =>
                String(cabecalho)
                    .replace(
                        /^\uFEFF/,
                        ""
                    )
                    .trim()
                    .toLowerCase()
        );


    const indice = {};


    cabecalhos.forEach(
        (
            nome,
            posicao
        ) => {

            indice[nome] =
                posicao;
        }
    );


    const obrigatorias = [
        "nome",
        "time",
        "data",
        "adversario",
        "minutos",
        "pts",
        "reb",
        "ast",
        "tpm",
        "stl",
        "blk"
    ];


    const faltando =
        obrigatorias.filter(
            coluna =>
                indice[coluna] ===
                undefined
        );


    if (faltando.length > 0) {

        throw new Error(
            "Colunas ausentes: " +
            faltando.join(", ")
        );
    }


    const mapa =
        new Map();


    linhas
        .slice(1)
        .forEach(
            colunas => {

                const nome =
                    valorCSV(
                        colunas,
                        indice.nome
                    );


                if (!nome) {
                    return;
                }


                const time =
                    valorCSV(
                        colunas,
                        indice.time
                    );


                if (!mapa.has(nome)) {

                    mapa.set(
                        nome,
                        {
                            nome,
                            time,
                            jogos: []
                        }
                    );
                }


                mapa
                    .get(nome)
                    .jogos
                    .push({

                        data:
                            valorCSV(
                                colunas,
                                indice.data
                            ),

                        adversario:
                            valorCSV(
                                colunas,
                                indice.adversario
                            ),

                        casa_fora:
                            valorCSV(
                                colunas,
                                indice.casa_fora
                            ),

                        minutos:
                            numeroCSV(
                                colunas,
                                indice.minutos
                            ),

                        pts:
                            numeroCSV(
                                colunas,
                                indice.pts
                            ),

                        reb:
                            numeroCSV(
                                colunas,
                                indice.reb
                            ),

                        ast:
                            numeroCSV(
                                colunas,
                                indice.ast
                            ),

                        tpm:
                            numeroCSV(
                                colunas,
                                indice.tpm
                            ),

                        stl:
                            numeroCSV(
                                colunas,
                                indice.stl
                            ),

                        blk:
                            numeroCSV(
                                colunas,
                                indice.blk
                            )
                    });
            }
        );


    return Array
        .from(mapa.values())
        .map(
            jogador => ({

                ...jogador,

                jogos:
                    ordenarJogos(
                        jogador.jogos
                    )
                        .slice(
                            0,
                            10
                        )
            })
        )
        .sort(
            (
                a,
                b
            ) =>
                a.nome.localeCompare(
                    b.nome,
                    "pt-BR"
                )
        );
}


/* ==================================================
   VALORES CSV
================================================== */

function valorCSV(
    colunas,
    posicao
) {

    if (posicao === undefined) {
        return "";
    }


    return String(
        colunas[posicao] ??
        ""
    ).trim();
}


function numeroCSV(
    colunas,
    posicao
) {

    const valor =
        valorCSV(
            colunas,
            posicao
        );


    if (valor === "") {
        return null;
    }


    const numero =
        Number(
            valor
                .replace(
                    /\s/g,
                    ""
                )
                .replace(
                    ",",
                    "."
                )
        );


    return Number.isFinite(numero)
        ? numero
        : null;
}


/* ==================================================
   DATAS E ORDENAÇÃO
   O dados.csv usa DD/MM/YYYY
================================================== */

function converterData(valor) {

    if (!valor) {
        return null;
    }


    const texto =
        String(valor)
            .trim();


    const partes =
        texto.match(
            /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/
        );


    if (!partes) {
        return null;
    }


    const dia =
        Number(partes[1]);

    const mes =
        Number(partes[2]);

    const ano =
        Number(partes[3]);


    const data =
        new Date(
            ano,
            mes - 1,
            dia
        );


    const dataValida =
        data.getFullYear() === ano &&
        data.getMonth() === mes - 1 &&
        data.getDate() === dia;


    return dataValida
        ? data
        : null;
}


function ordenarJogos(jogos) {

    return [
        ...jogos
    ].sort(
        (
            a,
            b
        ) => {

            const dataA =
                converterData(a.data);

            const dataB =
                converterData(b.data);


            if (
                !dataA &&
                !dataB
            ) {
                return 0;
            }


            if (!dataA) {
                return 1;
            }


            if (!dataB) {
                return -1;
            }


            return (
                dataB.getTime() -
                dataA.getTime()
            );
        }
    );
}


/* ==================================================
   EVENTOS
================================================== */

function configurarEventos() {

    elementos.busca
        .addEventListener(
            "input",
            atualizarTodaInterface
        );


    elementos.adicionarJogador
        .addEventListener(
            "click",
            adicionarJogadorSelecionado
        );


    elementos.seletorJogador
        .addEventListener(
            "change",
            atualizarBotaoAdicionar
        );


    elementos.seletorJogador
        .addEventListener(
            "keydown",
            evento => {

                if (evento.key === "Enter") {

                    evento.preventDefault();

                    adicionarJogadorSelecionado();
                }
            }
        );


    elementos.limparTimes
        .addEventListener(
            "click",
            limparSelecaoTimes
        );


    elementos.limparJogadores
        .addEventListener(
            "click",
            limparSelecaoJogadores
        );


    elementos.mostrarTodos
        .addEventListener(
            "click",
            () =>
                alterarModoExibicao(
                    "filtrados"
                )
        );


    elementos.mostrarSelecionados
        .addEventListener(
            "click",
            () =>
                alterarModoExibicao(
                    "selecionados"
                )
        );


    elementos.limparTudo
        .addEventListener(
            "click",
            limparTodosFiltros
        );
}


/* ==================================================
   TIMES
================================================== */

function criarOpcoesTimes() {

    const times = [
        ...new Set(
            jogadores
                .map(
                    jogador =>
                        jogador.time
                )
                .filter(Boolean)
        )
    ]
        .sort(
            (
                a,
                b
            ) =>
                a.localeCompare(
                    b,
                    "pt-BR"
                )
        );


    elementos.listaTimes.innerHTML =
        "";


    times.forEach(
        time => {

            const item =
                document.createElement(
                    "div"
                );


            item.className =
                "time-opcao";


            const input =
                document.createElement(
                    "input"
                );


            input.type =
                "checkbox";


            input.id =
                `time-${criarIdentificador(time)}`;


            input.value =
                time;


            const label =
                document.createElement(
                    "label"
                );


            label.htmlFor =
                input.id;


            label.textContent =
                time;


            input.addEventListener(
                "change",
                () => {

                    if (input.checked) {

                        estado
                            .timesSelecionados
                            .add(time);

                    } else {

                        estado
                            .timesSelecionados
                            .delete(time);
                    }


                    atualizarTodaInterface();
                }
            );


            item.appendChild(input);
            item.appendChild(label);

            elementos.listaTimes
                .appendChild(item);
        }
    );
}


function limparSelecaoTimes() {

    estado
        .timesSelecionados
        .clear();


    elementos.listaTimes
        .querySelectorAll(
            'input[type="checkbox"]'
        )
        .forEach(
            input => {

                input.checked =
                    false;
            }
        );


    atualizarTodaInterface();
}


/* ==================================================
   SELETOR DE JOGADORES
================================================== */

function preencherSeletorJogadores() {

    const valorAtual =
        elementos
            .seletorJogador
            .value;


    elementos
        .seletorJogador
        .innerHTML = "";


    const opcaoInicial =
        document.createElement(
            "option"
        );


    opcaoInicial.value = "";

    opcaoInicial.textContent =
        "Selecione um jogador";


    elementos
        .seletorJogador
        .appendChild(opcaoInicial);


    jogadores.forEach(
        jogador => {

            const opcao =
                document.createElement(
                    "option"
                );


            opcao.value =
                jogador.nome;


            opcao.textContent =
                `${jogador.nome} • ${jogador.time}`;


            opcao.disabled =
                estado
                    .jogadoresSelecionados
                    .has(jogador.nome);


            elementos
                .seletorJogador
                .appendChild(opcao);
        }
    );


    if (
        valorAtual &&
        !estado
            .jogadoresSelecionados
            .has(valorAtual)
    ) {

        elementos
            .seletorJogador
            .value =
                valorAtual;
    }


    atualizarBotaoAdicionar();
}


function atualizarBotaoAdicionar() {

    const nome =
        elementos
            .seletorJogador
            .value;


    elementos
        .adicionarJogador
        .disabled =
            !nome ||
            estado
                .jogadoresSelecionados
                .has(nome);
}


function adicionarJogadorSelecionado() {

    const nome =
        elementos
            .seletorJogador
            .value;


    if (
        !nome ||
        estado
            .jogadoresSelecionados
            .has(nome)
    ) {

        return;
    }


    estado
        .jogadoresSelecionados
        .add(nome);


    elementos
        .seletorJogador
        .value = "";


    preencherSeletorJogadores();
    atualizarTodaInterface();
}


function removerJogadorSelecionado(
    nome
) {

    estado
        .jogadoresSelecionados
        .delete(nome);


    preencherSeletorJogadores();
    atualizarTodaInterface();
}


function limparSelecaoJogadores() {

    estado
        .jogadoresSelecionados
        .clear();


    preencherSeletorJogadores();
    atualizarTodaInterface();
}


/* ==================================================
   CHIPS
================================================== */

function renderizarChipsSelecionados() {

    elementos
        .jogadoresSelecionados
        .innerHTML = "";


    const nomes =
        Array.from(
            estado.jogadoresSelecionados
        );


    nomes.forEach(
        nome => {

            const jogador =
                jogadores.find(
                    item =>
                        item.nome === nome
                );


            const chip =
                document.createElement(
                    "div"
                );


            chip.className =
                "jogador-chip";


            const texto =
                document.createElement(
                    "span"
                );


            texto.textContent =
                jogador
                    ? `${jogador.nome} • ${jogador.time}`
                    : nome;


            const remover =
                document.createElement(
                    "button"
                );


            remover.type =
                "button";


            remover.textContent =
                "×";


            remover.title =
                `Remover ${nome}`;


            remover.setAttribute(
                "aria-label",
                `Remover ${nome}`
            );


            remover.addEventListener(
                "click",
                () =>
                    removerJogadorSelecionado(
                        nome
                    )
            );


            chip.appendChild(texto);
            chip.appendChild(remover);


            elementos
                .jogadoresSelecionados
                .appendChild(chip);
        }
    );


    elementos
        .quantidadeSelecionados
        .textContent =
            estado
                .jogadoresSelecionados
                .size;
}


/* ==================================================
   MODO DE EXIBIÇÃO
================================================== */

function alterarModoExibicao(
    modo
) {

    estado.modoExibicao =
        modo;


    atualizarBotoesModo();
    atualizarTodaInterface();
}


function atualizarBotoesModo() {

    const mostrandoFiltrados =
        estado.modoExibicao ===
        "filtrados";


    elementos
        .mostrarTodos
        .classList
        .toggle(
            "ativo",
            mostrandoFiltrados
        );


    elementos
        .mostrarSelecionados
        .classList
        .toggle(
            "ativo",
            !mostrandoFiltrados
        );
}


/* ==================================================
   LIMPAR TUDO
================================================== */

function limparTodosFiltros() {

    estado
        .timesSelecionados
        .clear();


    estado
        .jogadoresSelecionados
        .clear();


    estado.modoExibicao =
        "filtrados";


    elementos.busca.value =
        "";


    elementos
        .seletorJogador
        .value = "";


    elementos.listaTimes
        .querySelectorAll(
            'input[type="checkbox"]'
        )
        .forEach(
            input => {

                input.checked =
                    false;
            }
        );


    preencherSeletorJogadores();
    atualizarTodaInterface();
}


/* ==================================================
   ORDENAÇÃO / INTERCALAÇÃO POR TIME
================================================== */

function ordenarPorTimesSelecionados(
    lista
) {

    const ordenarPorNome =
        grupo =>
            [
                ...grupo
            ].sort(
                (
                    a,
                    b
                ) =>
                    a.nome.localeCompare(
                        b.nome,
                        "pt-BR"
                    )
            );


    if (
        estado
            .timesSelecionados
            .size === 0
    ) {

        return ordenarPorNome(lista);
    }


    const ordemTimes =
        Array.from(
            estado.timesSelecionados
        );


    const jogadoresPorTime =
        ordemTimes.map(
            time =>
                ordenarPorNome(
                    lista.filter(
                        jogador =>
                            jogador.time === time
                    )
                )
        );


    const jogadoresForaDosTimes =
        ordenarPorNome(
            lista.filter(
                jogador =>
                    !estado
                        .timesSelecionados
                        .has(jogador.time)
            )
        );


    if (
        jogadoresPorTime.length ===
        1
    ) {

        return [
            ...jogadoresPorTime[0],
            ...jogadoresForaDosTimes
        ];
    }


    const jogadoresIntercalados =
        [];


    const maiorQuantidade =
        Math.max(
            ...jogadoresPorTime.map(
                grupo =>
                    grupo.length
            )
        );


    for (
        let posicao = 0;
        posicao < maiorQuantidade;
        posicao++
    ) {

        jogadoresPorTime.forEach(
            grupo => {

                const jogador =
                    grupo[posicao];


                if (jogador) {

                    jogadoresIntercalados
                        .push(jogador);
                }
            }
        );
    }


    return [
        ...jogadoresIntercalados,
        ...jogadoresForaDosTimes
    ];
}


/* ==================================================
   FILTRAGEM
================================================== */

// FILTRO_PARTICIPACAO_10_V1
function jogadorParticipouRecentemente(jogador) {
    return Array.isArray(jogador.jogos) && jogador.jogos.some(jogo => Number(jogo.minutos) > 0);
}
function configurarFiltroParticipacao() {
const busca = elementos.busca;
if (!busca || !busca.parentElement) return;

const rotulo = document.createElement('label');
rotulo.id = 'filtro-participacao-10';
rotulo.className = 'filtro-participacao-premium';

const texto = document.createElement('span');
texto.className = 'filtro-participacao-texto';

const titulo = document.createElement('strong');
titulo.textContent = 'Somente jogadores ativos';

const descricao = document.createElement('small');
descricao.textContent = 'Participaram de pelo menos 1 dos últimos 10 jogos';

texto.append(titulo, descricao);

const caixa = document.createElement('input');
caixa.type = 'checkbox';
caixa.checked = estado.somenteParticipantes;
caixa.className = 'filtro-participacao-input';

const trilho = document.createElement('span');
trilho.className = 'filtro-participacao-trilho';
trilho.setAttribute('aria-hidden', 'true');

rotulo.append(texto, caixa, trilho);
busca.insertAdjacentElement('afterend', rotulo);

caixa.addEventListener('change', () => {
estado.somenteParticipantes = caixa.checked;
atualizarTodaInterface();
});
}

function obterJogadoresExibidos() {

    const busca =
        normalizarTexto(
            elementos.busca.value
        );
    const participantes = jogadores.filter(j => !estado.somenteParticipantes || jogadorParticipouRecentemente(j));


    if (
        estado.modoExibicao ===
        "selecionados"
    ) {

        const selecionados =
            participantes.filter(
                jogador => {

                    const foiSelecionado =
                        estado
                            .jogadoresSelecionados
                            .has(jogador.nome);


                    const correspondeBusca =
                        normalizarTexto(
                            jogador.nome
                        )
                            .includes(busca);


                    return (
                        foiSelecionado &&
                        correspondeBusca
                    );
                }
            );


        return ordenarPorTimesSelecionados(
            selecionados
        );
    }


    const filtrados =
        participantes.filter(
            jogador => {

                const correspondeBusca =
                    normalizarTexto(
                        jogador.nome
                    )
                        .includes(busca);


                const correspondeTime =
                    estado
                        .timesSelecionados
                        .size === 0 ||
                    estado
                        .timesSelecionados
                        .has(jogador.time);


                return (
                    correspondeBusca &&
                    correspondeTime
                );
            }
        );


    return ordenarPorTimesSelecionados(
        filtrados
    );
}


/* ==================================================
   ATUALIZAÇÃO GERAL
================================================== */

function atualizarTodaInterface() {

    renderizarChipsSelecionados();
    atualizarBotoesModo();
    atualizarBotaoAdicionar();


    const lista =
        obterJogadoresExibidos();


    renderizarJogadores(lista);
}


/* ==================================================
   RENDERIZAÇÃO DOS JOGADORES
================================================== */

function renderizarJogadores(
    lista
) {

    elementos.lista.innerHTML =
        "";


    elementos.total.textContent =
        lista.length;


    if (lista.length === 0) {

        elementos
            .semResultados
            .hidden =
                false;


        if (
            estado.modoExibicao ===
                "selecionados" &&
            estado
                .jogadoresSelecionados
                .size === 0
        ) {

            atualizarStatus(
                "Nenhum jogador foi selecionado."
            );

        } else {

            atualizarStatus(
                "Nenhum jogador encontrado com os filtros selecionados."
            );
        }


        return;
    }


    elementos
        .semResultados
        .hidden =
            true;


    renderizarCabecalhoTimes();


    lista.forEach(
        jogador => {

            elementos.lista
                .appendChild(
                    criarCardJogador(jogador)
                );
        }
    );


    atualizarStatus(
        criarMensagemStatus(
            lista.length
        )
    );
}


/* ==================================================
   CABEÇALHO DO CONFRONTO
================================================== */

function renderizarCabecalhoTimes() {

    const times =
        Array.from(
            estado.timesSelecionados
        );


    if (times.length === 0) {

        return;
    }


    const cabecalho =
        document.createElement(
            "section"
        );


    cabecalho.className =
        "cabecalho-confronto";


    const titulo =
        document.createElement(
            "div"
        );


    titulo.className =
        "confronto-titulo";


    titulo.textContent =
        times.length >= 2
            ? "CONFRONTO"
            : "TIME SELECIONADO";


    cabecalho.appendChild(titulo);


    const conteudo =
        document.createElement(
            "div"
        );


    conteudo.className =
        "confronto-conteudo";


    const timesExibidos =
        times.slice(
            0,
            2
        );


    if (
        timesExibidos.length ===
        1
    ) {

        conteudo
            .classList
            .add("um-time");
    }


    timesExibidos.forEach(
        (
            time,
            indice
        ) => {

            if (indice === 1) {

                const versus =
                    document.createElement(
                        "div"
                    );


                versus.className =
                    "confronto-versus";


                versus.textContent =
                    "×";


                conteudo.appendChild(
                    versus
                );
            }


            const bloco =
                document.createElement(
                    "div"
                );


            bloco.className =
                "confronto-time";


            bloco.dataset.time =
                time;


            const sigla =
                document.createElement(
                    "strong"
                );


            sigla.className =
                "confronto-sigla";


            sigla.textContent =
                time;


            const nome =
                document.createElement(
                    "span"
                );


            nome.className =
                "confronto-nome";


            nome.textContent =
                nomesTimes[time] ||
                time;


            bloco.appendChild(sigla);
            bloco.appendChild(nome);

            conteudo.appendChild(bloco);
        }
    );


    cabecalho.appendChild(
        conteudo
    );


    if (times.length > 2) {

        const outros =
            document.createElement(
                "div"
            );


        outros.className =
            "confronto-outros";


        outros.textContent =
            `+ ${times.length - 2} time(s) selecionado(s)`;


        cabecalho.appendChild(
            outros
        );
    }


    elementos.lista.appendChild(
        cabecalho
    );
}


/* ==================================================
   MENSAGEM DE STATUS
================================================== */

function criarMensagemStatus(
    quantidade
) {

    const partes = [];


    partes.push(
        `${quantidade} jogador(es) exibido(s)`
    );


    if (
        estado
            .timesSelecionados
            .size > 0
    ) {

        partes.push(
            Array.from(
                estado.timesSelecionados
            ).join(" → ")
        );
    }


    if (
        estado
            .jogadoresSelecionados
            .size > 0
    ) {

        partes.push(
            `${estado.jogadoresSelecionados.size} selecionado(s)`
        );
    }


    if (
        estado.modoExibicao ===
        "selecionados"
    ) {

        partes.push(
            "modo somente selecionados"
        );
    }


    return (
        partes.join(" • ") +
        "."
    );
}


/* ==================================================
   CARD DO JOGADOR
================================================== */

function criarCardJogador(
    jogador
) {

    const fragmento =
        elementos
            .template
            .content
            .cloneNode(true);


    definirTexto(
        fragmento,
        ".jogador-nome",
        jogador.nome
    );


    definirTexto(
        fragmento,
        ".jogador-equipe",
        `${nomesTimes[jogador.time] || jogador.time} · ${jogador.time}`
    );


    definirTexto(
        fragmento,
        ".jogador-jogos",
        jogador.jogos.length === 1
            ? "1 jogo recente"
            : `${jogador.jogos.length} jogos recentes`
    );


    configurarFotoJogador(
        fragmento,
        jogador
    );


    const medias =
        calcularMedias(
            jogador.jogos
        );


    definirTexto(
        fragmento,
        ".media-pts",
        medias.pts
    );


    definirTexto(
        fragmento,
        ".media-reb",
        medias.reb
    );


    definirTexto(
        fragmento,
        ".media-ast",
        medias.ast
    );


    definirTexto(
        fragmento,
        ".media-tpm",
        medias.tpm
    );


    definirTexto(
        fragmento,
        ".media-stl",
        medias.stl
    );


    definirTexto(
        fragmento,
        ".media-blk",
        medias.blk
    );


    inserirComparacao(fragmento, jogador, medias);
    const corpo =
        fragmento.querySelector(
            ".jogos-corpo"
        );


    if (
        jogador.jogos.length ===
        0
    ) {

        corpo.appendChild(
            criarLinhaSemJogos()
        );

    } else {

        jogador.jogos.forEach(
            jogo => {

                corpo.appendChild(
                    criarLinhaJogo(jogo)
                );
            }
        );
    }


    return fragmento;
}


/* ==================================================
   FOTO DO JOGADOR
================================================== */


// NBA_MEDIAS_V1
async function carregarMediasTemporada() {
    mediasTemporada = new Map();
    try {
        const resposta = await fetch('./medias_temporada.csv', {cache:'no-store'});
        if (!resposta.ok) throw Error('CSV nao disponivel');
        const texto = await resposta.text();
        const linhas = parseCSV(texto, detectarSeparador(texto));
        const campos = linhas.shift().map(c => c.replace(/^\uFEFF/, '').trim().toLowerCase());
        const idx = Object.fromEntries(campos.map((c,i)=>[c,i]));
        const obrigatorios = ['nome','situacao','jogos','minutos','pts','reb','ast','tpm','stl','blk'];
        if (obrigatorios.some(c=>idx[c]===undefined)) throw Error('Colunas ausentes');
        const mapa = new Map();
        for (const linha of linhas) {
            const nome = valorCSV(linha,idx.nome);
            if (!nome || mapa.has(nome)) throw Error('Nome duplicado ou vazio');
            const situacao = valorCSV(linha,idx.situacao);
            if (!['ok','indisponivel'].includes(situacao)) throw Error('Situacao invalida');
            const item = {situacao};
            for (const campo of obrigatorios.slice(2)) {
                const bruto = valorCSV(linha,idx[campo]);
                const valor = bruto === '' ? null : Number(bruto.replace(',','.'));
                if (situacao==='ok' && (!Number.isFinite(valor) || valor<0)) throw Error('Valor invalido');
                if (situacao==='indisponivel' && bruto!=='') throw Error('Valor inesperado');
                item[campo]=valor;
            }
            mapa.set(nome,item);
        }
        if (mapa.size!==jogadores.length || jogadores.some(j=>!mapa.has(j.nome))) throw Error('Jogadores divergentes');
        mediasTemporada=mapa;
    } catch(e) {
        console.warn('Medias de temporada indisponiveis; dados recentes preservados',e);
    }
}
function inserirComparacao(fragmento, jogador, recentes) {
    // NBA_MEDIAS_LAYOUT_COMPACTO_V1
    const campos = [
        ['PTS','pts'], ['REB','reb'], ['AST','ast'],
        ['3PM','tpm'], ['STL','stl'], ['BLK','blk']
    ];
    const elementosMedia = campos.map(([,campo]) => fragmento.querySelector('.media-' + campo));
    if (elementosMedia.some(el => !el)) return;
    let recipiente = elementosMedia[0].parentElement;
    while (recipiente && !elementosMedia.every(el => recipiente.contains(el))) {
        recipiente = recipiente.parentElement;
    }
    if (!recipiente) return;
    // Mantem os seis indicadores existentes e seus estilos originais.
    const grupo = document.createElement('div');
    grupo.style.cssText = 'display:flex;flex-wrap:wrap;gap:6px;justify-content:flex-end;';
    while (recipiente.firstChild) grupo.appendChild(recipiente.firstChild);
    recipiente.style.cssText += ';display:flex;flex-direction:column;align-items:stretch;gap:7px;';
    const rotuloRecentes = document.createElement('div');
    rotuloRecentes.textContent = 'ULTIMOS 10 JOGOS';
    rotuloRecentes.style.cssText = 'font-size:10px;font-weight:800;letter-spacing:.06em;text-align:right;opacity:.7;';
    recipiente.append(rotuloRecentes, grupo);

    const temporada = mediasTemporada.get(jogador.nome);
    const rotuloTemporada = document.createElement('div');
    rotuloTemporada.textContent = 'TEMPORADA COMPLETA';
    rotuloTemporada.style.cssText = rotuloRecentes.style.cssText;
    const linhaTemporada = document.createElement('div');
    linhaTemporada.style.cssText = grupo.style.cssText;
    for (const [sigla, campo] of campos) {
        const original = elementosMedia[campos.findIndex(([, c]) => c === campo)];
        const caixaOriginal = original.parentElement;
        const caixa = caixaOriginal.cloneNode(true);
        const valor = caixa.querySelector('.media-' + campo);
        const numero = temporada?.situacao === 'ok' ? temporada[campo] : null;
        if (valor) {
            valor.textContent = Number.isFinite(numero)
                ? numero.toFixed(1).replace('.', ',') : 'N/D';
        }
        linhaTemporada.appendChild(caixa);
    }
    recipiente.append(rotuloTemporada, linhaTemporada);
}

function configurarFotoJogador(
    fragmento,
    jogador
) {

    const recipiente =
        fragmento.querySelector(
            ".jogador-time"
        );


    if (!recipiente) {
        return;
    }


    const mostrarSigla =
        () => {

            recipiente.innerHTML =
                "";


            recipiente.textContent =
                jogador.time ||
                "-";


            recipiente
                .classList
                .remove(
                    "tem-foto"
                );
        };


    const nbaId =
        idsJogadores[
            jogador.nome
        ];


    if (!nbaId) {

        mostrarSigla();

        return;
    }


    const imagem =
        document.createElement(
            "img"
        );


    imagem.alt =
        `Foto de ${jogador.nome}`;


    imagem.loading =
        "lazy";


    imagem.decoding =
        "async";


    imagem.referrerPolicy =
        "no-referrer";


    imagem.src =
        `https://cdn.nba.com/headshots/nba/latest/260x190/${nbaId}.png`;


    imagem.addEventListener(
        "load",
        () => {

            recipiente
                .classList
                .add(
                    "tem-foto"
                );
        },
        {
            once: true
        }
    );


    imagem.addEventListener(
        "error",
        mostrarSigla,
        {
            once: true
        }
    );


    recipiente.innerHTML =
        "";


    recipiente.appendChild(
        imagem
    );
}


/* ==================================================
   DEFINIR TEXTO
================================================== */

function definirTexto(
    fragmento,
    seletor,
    valor
) {

    const elemento =
        fragmento.querySelector(
            seletor
        );


    if (elemento) {

        elemento.textContent =
            valor;
    }
}


/* ==================================================
   LINHAS DOS JOGOS
================================================== */

function criarLinhaJogo(
    jogo
) {

    const linha =
        document.createElement(
            "tr"
        );


    /*
        Jogos com zero minuto continuam visíveis,
        mas podem ser identificados visualmente
        pela coluna MIN.
    */

    if (jogo.minutos === 0) {

        linha.classList.add(
            "jogo-nao-disputado"
        );
    }


    const valores = [

        formatarData(
            jogo.data
        ),

        jogo.adversario ||
            "-",

        formatarNumero(
            jogo.minutos
        ),

        formatarNumero(
            jogo.pts
        ),

        formatarNumero(
            jogo.reb
        ),

        formatarNumero(
            jogo.ast
        ),

        formatarNumero(
            jogo.tpm
        ),

        formatarNumero(
            jogo.stl
        ),

        formatarNumero(
            jogo.blk
        )
    ];


    valores.forEach(
        valor => {

            const celula =
                document.createElement(
                    "td"
                );


            celula.textContent =
                valor;


            linha.appendChild(
                celula
            );
        }
    );


    return linha;
}


function criarLinhaSemJogos() {

    const linha =
        document.createElement(
            "tr"
        );


    const celula =
        document.createElement(
            "td"
        );


    celula.colSpan =
        9;


    celula.textContent =
        "Nenhum jogo disponível.";


    celula.style.textAlign =
        "center";


    linha.appendChild(
        celula
    );


    return linha;
}


/* ==================================================
   MÉDIAS
================================================== */

function calcularMedias(
    jogos
) {

    /*
        Somente partidas com minutos maiores que zero
        entram no cálculo das médias.

        Partidas com MIN = 0 continuam aparecendo
        na tabela, mas não reduzem as médias.
    */

    const jogosDisputados =
        jogos.filter(
            jogo =>
                typeof jogo.minutos ===
                    "number" &&
                Number.isFinite(
                    jogo.minutos
                ) &&
                jogo.minutos > 0
        );


    return {

        pts:
            calcularMedia(
                jogosDisputados,
                "pts"
            ),

        reb:
            calcularMedia(
                jogosDisputados,
                "reb"
            ),

        ast:
            calcularMedia(
                jogosDisputados,
                "ast"
            ),

        tpm:
            calcularMedia(
                jogosDisputados,
                "tpm"
            ),

        stl:
            calcularMedia(
                jogosDisputados,
                "stl"
            ),

        blk:
            calcularMedia(
                jogosDisputados,
                "blk"
            )
    };
}


function calcularMedia(
    jogos,
    campo
) {

    const valores =
        jogos
            .map(
                jogo =>
                    jogo[campo]
            )
            .filter(
                valor =>
                    typeof valor ===
                        "number" &&
                    Number.isFinite(
                        valor
                    )
            );


    if (valores.length === 0) {

        return "-";
    }


    const soma =
        valores.reduce(
            (
                total,
                valor
            ) =>
                total +
                valor,
            0
        );


    return (
        soma /
        valores.length
    )
        .toFixed(1)
        .replace(
            ".",
            ","
        );
}


/* ==================================================
   FORMATAÇÃO
================================================== */

function formatarData(
    valor
) {

    const data =
        converterData(valor);


    if (!data) {

        return (
            valor ||
            "-"
        );
    }


    const dia =
        String(
            data.getDate()
        ).padStart(
            2,
            "0"
        );


    const mes =
        String(
            data.getMonth() + 1
        ).padStart(
            2,
            "0"
        );


    const ano =
        data.getFullYear();


    return `${dia}/${mes}/${ano}`;
}


function formatarNumero(
    valor
) {

    if (
        valor === null ||
        valor === undefined ||
        !Number.isFinite(valor)
    ) {

        return "-";
    }


    return valor
        .toLocaleString(
            "pt-BR"
        );
}


function normalizarTexto(
    valor
) {

    return String(
        valor ||
        ""
    )
        .normalize("NFD")
        .replace(
            /[\u0300-\u036f]/g,
            ""
        )
        .toLowerCase()
        .trim();
}


function criarIdentificador(
    valor
) {

    return normalizarTexto(valor)
        .replace(
            /[^a-z0-9]+/g,
            "-"
        )
        .replace(
            /^-+|-+$/g,
            ""
        );
}


function atualizarStatus(
    texto
) {

    elementos
        .status
        .textContent =
            texto;
}

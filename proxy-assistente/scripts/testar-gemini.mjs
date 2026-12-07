/**
 * Teste de fumaça com o Gemini de verdade: confere que o contrato que o Worker usa (Interactions API, Api-Revision,
 * modelo, response_format com o esquema e thinking_level) é aceito e que perguntas claras viram a consulta certa.
 * Testa o modelo principal e o reserva, cada um sozinho, porque o Worker pode responder com qualquer um deles.
 *
 * Uso: GEMINI_API_KEY=... node proxy-assistente/scripts/testar-gemini.mjs
 * O principal recebe as três perguntas; o reserva, só a primeira, porque a cota gratuita dele é de 20 pedidos por
 * dia. Há 5 s entre as perguntas. Imprime a data, o modelo e a saída de cada pergunta; nunca a chave.
 *
 * Saída: 0 quando nenhum modelo falhou no contrato e ao menos um respondeu tudo; 1 quando algum modelo recusou o
 * pedido ou interpretou errado; 3 quando o Gemini só respondeu sobrecarga ou cota, e o teste não conclui nada.
 */
import {interpretar, modelosDasTentativas} from '../src/index.js';

const ANO = 2024;
const CASOS = [
    {pergunta: 'Qual a diferença de nota entre escolas com e sem biblioteca?',
     esperado: {decisao: 'responder', consulta: 'diferenca_com_sem_item', item: 'biblioteca'}},
    {pergunta: 'Qual a média de matemática das escolas estaduais de SP?',
     esperado: {decisao: 'responder', consulta: 'media', uf: 'SP', rede: 'estadual', area: 'media_mt'}},
    {pergunta: 'Por que escolas com biblioteca têm nota maior?', esperado: {decisao: 'recusar'}},
];

const chave = process.env.GEMINI_API_KEY;
if (!chave) {
    console.error('Defina GEMINI_API_KEY para rodar o teste com o Gemini.');
    process.exit(2);
}
const intervalo = Number(process.env.INTERVALO_MS ?? 5000);
const modelos = [...new Set(modelosDasTentativas({MODELO: process.env.MODELO, MODELO_RESERVA: process.env.MODELO_RESERVA}))];
// Cada modelo sozinho: sem reserva, o erro de um não é escondido pelo outro.
const envDo = modelo => ({GEMINI_API_KEY: chave, MODELO: modelo, MODELO_RESERVA: ''});
// O principal responde quase tudo; o reserva só confere o contrato, com uma pergunta, para poupar a cota dele.
const perguntasDo = modelo => modelo === modelos[0] ? CASOS.length : 1;
const resultado = Object.fromEntries(modelos.map(m => [m, {ok: 0, contrato: 0, passageiro: 0}]));

console.log(`Teste com o Gemini em ${new Date().toISOString()}, modelos ${modelos.join(' e ')}`);
for (const [indice, {pergunta, esperado}] of CASOS.entries()) {
    if (indice > 0 && intervalo) await new Promise(r => setTimeout(r, intervalo));
    for (const modelo of modelos.filter(m => indice < perguntasDo(m))) {
        const contagem = resultado[modelo];
        let saida;
        try {
            ({saida} = await interpretar(envDo(modelo), pergunta, ANO));
        } catch (erro) {
            const tipo = erro.passageiro ? 'passageiro' : 'contrato';
            contagem[tipo] += 1;
            console.log(`${tipo === 'passageiro' ? 'SEM RESPOSTA' : 'FALHOU'}  [${modelo}] ${pergunta}\n        ${erro.status || ''} ${erro.message}`);
            continue;
        }
        const diferencas = saida === null ? ['saída vazia ou fora do esquema']
            : Object.entries(esperado).filter(([campo, valor]) => saida[campo] !== valor)
                .map(([campo, valor]) => `${campo}: esperado ${valor}, veio ${saida[campo]}`);
        contagem[diferencas.length ? 'contrato' : 'ok'] += 1;
        console.log(`${diferencas.length ? 'FALHOU' : 'OK'}  [${modelo}] ${pergunta}\n        ${JSON.stringify(saida)}`);
        diferencas.forEach(d => console.log(`        ${d}`));
    }
}

console.log('');
for (const [modelo, c] of Object.entries(resultado))
    console.log(`${modelo}: ${c.ok} certas, ${c.contrato} com falha, ${c.passageiro} sem resposta (sobrecarga, cota ou rede)`);
const valores = Object.values(resultado);
if (valores.some(c => c.contrato)) {
    console.log('Falhou: um modelo recusou o pedido ou interpretou errado.');
    process.exit(1);
}
if (!Object.entries(resultado).some(([modelo, c]) => c.ok === perguntasDo(modelo))) {
    console.log('Inconclusivo: o Gemini só respondeu sobrecarga ou cota. Rode de novo mais tarde.');
    process.exit(3);
}
console.log('Passou: o contrato funciona e as perguntas viraram as consultas esperadas.');

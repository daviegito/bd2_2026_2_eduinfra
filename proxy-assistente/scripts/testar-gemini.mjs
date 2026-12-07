/**
 * Teste de fumaça com o Gemini de verdade: confere que o contrato que o Worker usa (Interactions API, Api-Revision,
 * modelo, response_format com o esquema e thinking_level) é aceito e que perguntas claras viram a consulta certa.
 *
 * Uso: GEMINI_API_KEY=... node proxy-assistente/scripts/testar-gemini.mjs
 * Gasta cinco pedidos da cota gratuita. Imprime a data, o modelo e a saída de cada pergunta; nunca a chave.
 */
import {interpretar} from '../src/index.js';

const ANO = 2024;
const CASOS = [
    {pergunta: 'Qual a diferença de nota entre escolas com e sem biblioteca?',
     esperado: {decisao: 'responder', consulta: 'diferenca_com_sem_item', item: 'biblioteca'}},
    {pergunta: 'Qual a média de matemática das escolas estaduais de SP?',
     esperado: {decisao: 'responder', consulta: 'media', uf: 'SP', rede: 'estadual', area: 'media_mt'}},
    {pergunta: 'Quantas escolas do Censo têm acesso à internet no Ceará?',
     esperado: {decisao: 'responder', consulta: 'situacao_do_item', uf: 'CE', item: 'internet'}},
    {pergunta: 'Por que escolas com biblioteca têm nota maior?', esperado: {decisao: 'recusar'}},
    {pergunta: 'Qual a média no ENEM das escolas de Campinas?', esperado: {decisao: 'recusar'}},
];

const chave = process.env.GEMINI_API_KEY;
if (!chave) {
    console.error('Defina GEMINI_API_KEY para rodar o teste com o Gemini.');
    process.exit(2);
}
const env = {GEMINI_API_KEY: chave, MODELO: process.env.MODELO || undefined};

console.log(`Teste com o Gemini em ${new Date().toISOString()}`);
let falhas = 0;
for (const {pergunta, esperado} of CASOS) {
    let resultado;
    try {
        resultado = await interpretar(env, pergunta, ANO);
    } catch (erro) {
        // Erro de contrato (campo, modelo ou revisão da API errados) chega aqui como 502 "recusou o pedido".
        console.log(`FALHOU  ${pergunta}\n        ${erro.status || ''} ${erro.message}`);
        falhas += 1;
        continue;
    }
    const {saida, modelo} = resultado;
    const diferencas = saida === null ? ['saída vazia ou fora do esquema']
        : Object.entries(esperado).filter(([campo, valor]) => saida[campo] !== valor)
            .map(([campo, valor]) => `${campo}: esperado ${valor}, veio ${saida[campo]}`);
    console.log(`${diferencas.length ? 'FALHOU' : 'OK    '}  ${pergunta}\n        modelo ${modelo}: ${JSON.stringify(saida)}`);
    diferencas.forEach(d => console.log(`        ${d}`));
    if (diferencas.length) falhas += 1;
}
console.log(falhas ? `${falhas} de ${CASOS.length} perguntas falharam.` : `As ${CASOS.length} perguntas passaram.`);
process.exit(falhas ? 1 : 0);

// Dados compartilhados pelas páginas do Selenium Lab (formulário e consulta processual).
const ESTADOS = {
  AC: { nome: "Acre", cidades: ["Rio Branco"] },
  AL: { nome: "Alagoas", cidades: ["Maceió", "Arapiraca"] },
  AP: { nome: "Amapá", cidades: ["Macapá"] },
  AM: { nome: "Amazonas", cidades: ["Manaus", "Parintins"] },
  BA: { nome: "Bahia", cidades: ["Salvador", "Feira de Santana", "Vitória da Conquista", "Ilhéus"] },
  CE: { nome: "Ceará", cidades: ["Fortaleza", "Juazeiro do Norte", "Sobral", "Caucaia"] },
  DF: { nome: "Distrito Federal", cidades: ["Brasília"] },
  ES: { nome: "Espírito Santo", cidades: ["Vitória", "Vila Velha"] },
  GO: { nome: "Goiás", cidades: ["Goiânia", "Anápolis"] },
  MA: { nome: "Maranhão", cidades: ["São Luís", "Imperatriz"] },
  MT: { nome: "Mato Grosso", cidades: ["Cuiabá", "Rondonópolis"] },
  MS: { nome: "Mato Grosso do Sul", cidades: ["Campo Grande", "Dourados"] },
  MG: { nome: "Minas Gerais", cidades: ["Belo Horizonte", "Uberlândia", "Juiz de Fora", "Contagem"] },
  PA: { nome: "Pará", cidades: ["Belém", "Santarém"] },
  PB: { nome: "Paraíba", cidades: ["João Pessoa", "Campina Grande"] },
  PR: { nome: "Paraná", cidades: ["Curitiba", "Londrina", "Maringá", "Cascavel"] },
  PE: { nome: "Pernambuco", cidades: ["Recife", "Olinda", "Jaboatão dos Guararapes", "Caruaru", "Petrolina"] },
  PI: { nome: "Piauí", cidades: ["Teresina", "Parnaíba"] },
  RJ: { nome: "Rio de Janeiro", cidades: ["Rio de Janeiro", "Niterói", "Petrópolis", "Duque de Caxias"] },
  RN: { nome: "Rio Grande do Norte", cidades: ["Natal", "Mossoró"] },
  RS: { nome: "Rio Grande do Sul", cidades: ["Porto Alegre", "Caxias do Sul", "Pelotas", "Santa Maria"] },
  RO: { nome: "Rondônia", cidades: ["Porto Velho"] },
  RR: { nome: "Roraima", cidades: ["Boa Vista"] },
  SC: { nome: "Santa Catarina", cidades: ["Florianópolis", "Joinville", "Blumenau"] },
  SP: { nome: "São Paulo", cidades: ["São Paulo", "Campinas", "Santos", "Ribeirão Preto", "Sorocaba"] },
  SE: { nome: "Sergipe", cidades: ["Aracaju"] },
  TO: { nome: "Tocantins", cidades: ["Palmas"] },
};

// Estados disponíveis no portal de consulta processual (aulas 177-178)
const ESTADOS_CONSULTA = ["SP", "RJ", "MG", "PE", "BA", "RS", "PR", "CE"];

// Gera um número "aleatório" mas sempre igual para o mesmo texto (resultado reprodutível)
function hashTexto(texto) {
  let h = 0;
  for (const caractere of String(texto)) h = (h * 31 + caractere.charCodeAt(0)) >>> 0;
  return h;
}

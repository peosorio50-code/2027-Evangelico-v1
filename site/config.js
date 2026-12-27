// Cada Manhã: configuração do site. É o único arquivo para editar antes de subir.
window.CFG = {
  API: "https://api.mapadaalma.online",        // servidor que prepara a amostra grátis e conta os eventos
  CHECKOUT_MENSAL: "",                          // link da Kiwify, ex.: "https://pay.kiwify.com.br/AbCdEf1"
  CHECKOUT_ANUAL: "",
  MENSAL: 19.90,                                // iguais aos da Kiwify
  ANUAL: 127,
  GARANTIA_DIAS: 15,                            // igual ao configurado na Kiwify (mínimo por lei: 7)
  INICIO: "2027-01-04",                         // primeira manhã enviada. Depois dela, a página passa a dizer "amanhã"
  PIXEL: "",                                    // pixel do Meta da marca evangélica
  CONTATO: "contato@meuversiculo.online",
  GRATIS: 2,                                    // amostras grátis por aparelho
  // O título muda sozinho pela data. "ate" é o último dia em que ele aparece.
  // Para ver outro título antes da hora: ?titulo=1, ?titulo=2 ou ?titulo=3
  TITULOS: [
    { ate: "2027-01-03", h: "Não comece 2027 com o pé direito. Comece de joelhos." },
    { ate: "2027-01-24", h: "Separe 21 manhãs para entregar 2027 a Deus." },
    { ate: "2099-12-31", h: "Escreva uma linha sobre o seu dia. Receba uma oração para ele." },
  ],
};

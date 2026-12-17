"""Atlas Mundial Completo para Posts de Imagem Editorial — todos os ~195 países + 27 estados do Brasil + pontos turísticos e curiosidades reais."""
from __future__ import annotations

import random
from typing import Any

import httpx

CONTINENTS: list[dict[str, str]] = [
    {"id": "ALL", "label": "🌍 Todos os Países (Mundo Todo)"},
    {"id": "BR", "label": "🇧🇷 Brasil (27 Estados · Somente PT-BR)"},
    {"id": "SA", "label": "🌎 América do Sul"},
    {"id": "NA", "label": "🌎 América do Norte & Central"},
    {"id": "EU", "label": "🇪🇺 Europa"},
    {"id": "AS", "label": "🌏 Ásia & Oriente Médio"},
    {"id": "AF", "label": "🌍 África"},
    {"id": "OC", "label": "🌏 Oceania"},
]

# Todos os 27 estados brasileiros (UF) com lugares turísticos e curiosidades reais
BRAZIL_STATES: list[dict[str, Any]] = [
    {"uf": "AC", "name": "Acre", "region": "Norte", "places": [("Rio Branco", "história do ciclo da borracha e Revolução Acreana"), ("Xapuri", "terra de Chico Mendes e reservas extrativistas"), ("Serra do Divisor", "parque nacional de biodiversidade única na Amazônia")]},
    {"uf": "AL", "name": "Alagoas", "region": "Nordeste", "places": [("Maragogi", "galés e piscinas naturais na Costa dos Corais"), ("Piranhas", "cidade histórica às margens do Cânion do Xingó"), ("Penedo", "arquitetura barroca colonial às margens do Rio São Francisco")]},
    {"uf": "AP", "name": "Amapá", "region": "Norte", "places": [("Macapá", "Marco Zero da Linha do Equador e Fortaleza de São José"), ("Oiapoque", "extremo norte do Brasil na fronteira com a Guiana Francesa"), ("Serra do Navio", "vila planejada histórica no meio da floresta amazônica")]},
    {"uf": "AM", "name": "Amazonas", "region": "Norte", "places": [("Manaus", "Teatro Amazonas, Encontro das Águas e ciclo da borracha"), ("Presidente Figueiredo", "terra das cachoeiras e grutas na Amazônia"), ("Parintins", "ilha folclórica do Festival de Garantido e Caprichoso"), ("Novo Airão", "Arquipélago de Anavilhanas e artesanato amazônico")]},
    {"uf": "BA", "name": "Bahia", "region": "Nordeste", "places": [("Salvador", "Pelourinho, Elevador Lacerda e primeira capital do Brasil"), ("Lençóis", "Chapada Diamantina, ciclo do diamante e casarões tombados"), ("Porto Seguro", "marco histórico do descobrimento e falésias"), ("Cachoeira", "cidade heroica do Recôncavo Baiano e cultura afro-brasileira"), ("Morro de São Paulo", "ilha sem carros com praias numeradas e fortaleza colonial")]},
    {"uf": "CE", "name": "Ceará", "region": "Nordeste", "places": [("Jericoacoara", "dunas, Pedra Furada e lagoas de água cristalina"), ("Juazeiro do Norte", "história do Padre Cícero e maior romaria do Nordeste"), ("Canoa Quebrada", "falésias avermelhadas e tradição dos jangadeiros"), ("Guaramiranga", "serra úmida e fria em pleno Ceará e festival de jazz")]},
    {"uf": "DF", "name": "Distrito Federal", "region": "Centro-Oeste", "places": [("Brasília", "Plano Piloto de Lúcio Costa e obras de Oscar Niemeyer construídas em tempo recorde"), ("Lago Paranoá", "lago artificial planejado para amenizar o clima do cerrado")]},
    {"uf": "ES", "name": "Espírito Santo", "region": "Sudeste", "places": [("Domingos Martins", "Pedra Azul e imigração pomerana nas montanhas capixabas"), ("Vila Velha", "Convento da Penha no alto do penhasco de 154 metros"), ("Santa Teresa", "primeira cidade de colonização italiana no Brasil e terra dos beija-flores")]},
    {"uf": "GO", "name": "Goiás", "region": "Centro-Oeste", "places": [("Pirenópolis", "pedra-sabão, cachoeiras e Cavalhadas centenárias"), ("Cidade de Goiás", "antiga capital goiana, patrimônio da UNESCO e casa de Cora Coralina"), ("Alto Paraíso de Goiás", "Chapada dos Veadeiros e formações de cristal de quartzo"), ("Caldas Novas", "maior estância hidrotermal de águas quentes naturais do mundo")]},
    {"uf": "MA", "name": "Maranhão", "region": "Nordeste", "places": [("Barreirinhas", "Lençóis Maranhenses com dunas e lagoas sazonais de água da chuva"), ("São Luís", "maior acervo de azulejos portugueses da América Latina"), ("Alcântara", "ruínas históricas coloniais e centro de lançamentos espaciais"), ("Carolina", "Chapada das Mesas e Poço Azul de água cristalina")]},
    {"uf": "MT", "name": "Mato Grosso", "region": "Centro-Oeste", "places": [("Chapada dos Guimarães", "centro geodésico da América do Sul e paredões de arenito"), ("Nobres", "aquários naturais de flutuação e águas azul-turquesa"), ("Poconé", "portal do Pantanal Norte e rodovia Transpantaneira")]},
    {"uf": "MS", "name": "Mato Grosso do Sul", "region": "Centro-Oeste", "places": [("Bonito", "rios de águas cristalinas ricas em calcário e Gruta do Lago Azul"), ("Corumbá", "Capital do Pantanal, Porto Geral histórico e Estrada Parque"), ("Bodoquena", "serra calcária com nascentes e cachoeiras preservadas")]},
    {"uf": "MG", "name": "Minas Gerais", "region": "Sudeste", "places": [("Monte Alegre de Minas", "história e produção recorde de 149 milhões de abacaxis por ano"), ("Ouro Preto", "arquitetura barroca colonial, ciclo do ouro e Aleijadinho"), ("Tiradentes", "Maria Fumaça histórica, gastronomia mineira e Serra de São José"), ("Diamantina", "história dos diamantes, Vesperata e patrimônio da UNESCO"), ("Capitólio", "cânions do Lago de Furnas e Mar de Minas"), ("São Thomé das Letras", "casas de pedra quartzito no alto da montanha e lendas"), ("Brumadinho", "Instituto Inhotim, maior museu a céu aberto da América Latina")]},
    {"uf": "PA", "name": "Pará", "region": "Norte", "places": [("Alter do Chão", "praia de água doce no Rio Tapajós chamada de Caribe Amazônico"), ("Belém", "Mercado Ver-o-Peso, culinária paraense e Círio de Nazaré"), ("Ilha de Marajó", "maior ilha fluviomarinha do mundo, búfalos e cerâmica marajoara")]},
    {"uf": "PB", "name": "Paraíba", "region": "Nordeste", "places": [("João Pessoa", "Ponta do Seixas, o ponto mais oriental das Américas"), ("Campina Grande", "Maior São João do Mundo e história do ciclo do algodão"), ("Cabaceiras", "Roliúde Nordestina, Lajedo de Pai Mateus e menor índice de chuvas do país")]},
    {"uf": "PR", "name": "Paraná", "region": "Sul", "places": [("Foz do Iguaçu", "Cataratas do Iguaçu, uma das 7 Maravilhas da Natureza, e Usina de Itaipu"), ("Morretes", "trem histórico da Serra do Mar e tradição do barreado"), ("Prudentópolis", "maior comunidade ucraniana do Brasil e cachoeiras gigantes"), ("Ilha do Mel", "ilha preservada sem carros e Farol das Conchas")]},
    {"uf": "PE", "name": "Pernambuco", "region": "Nordeste", "places": [("Olinda", "ladeiras coloniais, frevo, maracatu e bonecos gigantes"), ("Fernando de Noronha", "arquipélago vulcânico com Baía do Sancho e preservação marinha"), ("Petrolina", "agricultura irrigada no São Francisco e exportação de frutas para o mundo"), ("Caruaru", "Feira de Caruaru, Alto do Moura e Mestre Vitalino")]},
    {"uf": "PI", "name": "Piauí", "region": "Nordeste", "places": [("São Raimundo Nonato", "Parque Nacional da Serra da Capivara e pinturas rupestres milenares"), ("Parnaíba", "Delta do Parnaíba, único delta em mar aberto das Américas"), ("Pedro II", "única cidade brasileira produtora de opalas nobres e clima serrano")]},
    {"uf": "RJ", "name": "Rio de Janeiro", "region": "Sudeste", "places": [("Paraty", "centro histórico colonial onde a maré entra nas ruas e Caminho do Ouro"), ("Petrópolis", "Cidade Imperial, Palácio de Cristal e Museu Imperial"), ("Arraial do Cabo", "fenômeno da ressurgência marinha e águas azul-caribe"), ("Rio de Janeiro", "Cristo Redentor, Pão de Açúcar e Floresta da Tijuca")]},
    {"uf": "RN", "name": "Rio Grande do Norte", "region": "Nordeste", "places": [("Natal", "Forte dos Reis Magos e maior cajueiro do mundo em Pirangi"), ("Pipa", "falésias, golfinhos na Baía dos Golfinhos e preservação atlântica"), ("São Miguel do Gostoso", "esquina do continente sul-americano e ventos constantes")]},
    {"uf": "RS", "name": "Rio Grande do Sul", "region": "Sul", "places": [("Gramado", "colonização europeia, chocolate artesanal e arquitetura bávara"), ("Bento Gonçalves", "Vale dos Vinhedos, imigração italiana e Maria Fumaça"), ("Cambará do Sul", "Cânion Itaimbezinho e Cânion Fortaleza nos Aparados da Serra"), ("São Miguel das Missões", "ruínas jesuíticas guaranis patrimônio da UNESCO")]},
    {"uf": "RO", "name": "Rondônia", "region": "Norte", "places": [("Porto Velho", "história da lendária Estrada de Ferro Madeira-Mamoré"), ("Costa Marques", "Real Forte Príncipe da Beira no meio da fronteira amazônica")]},
    {"uf": "RR", "name": "Roraima", "region": "Norte", "places": [("Monte Roraima", "tepui milenar na tríplice fronteira com fauna endêmica"), ("Boa Vista", "única capital brasileira totalmente no hemisfério norte e traçado em leque")]},
    {"uf": "SC", "name": "Santa Catarina", "region": "Sul", "places": [("Pomerode", "cidade mais alemã do Brasil, casas enxaimel e Festa Pomerana"), ("Urubici", "Serra do Corvo Branco, Morro da Igreja e temperaturas abaixo de zero"), ("Nova Veneza", "gôndola original vinda de Veneza e culinária italiana"), ("Florianópolis", "Ilha da Magia, Ponte Hercílio Luz e 42 praias")]},
    {"uf": "SP", "name": "São Paulo", "region": "Sudeste", "places": [("Holambra", "imigração holandesa e Capital Nacional das Flores"), ("Campos do Jordão", "cidade mais alta do Brasil na Serra da Mantiqueira"), ("Brotas", "ecoturismo, rafting no Rio Jacaré-Pepira e fazendas de café"), ("Santos", "maior porto da América Latina, Museu do Café e maior jardim de orla do mundo"), ("Paranapiacaba", "vila ferroviária inglesa histórica envolta em neblina")]},
    {"uf": "SE", "name": "Sergipe", "region": "Nordeste", "places": [("São Cristóvão", "quarta cidade mais antiga do Brasil e Praça São Francisco patrimônio da UNESCO"), ("Canindé de São Francisco", "Cânion do Xingó de águas esmeralda no Rio São Francisco"), ("Laranjeiras", "berço da cultura folclórica sergipana e engenhos históricos")]},
    {"uf": "TO", "name": "Tocantins", "region": "Norte", "places": [("Mateiros", "Jalapão, fervedouros onde ninguém afunda e artesanato de capim dourado"), ("Palmas", "capital mais jovem do Brasil planejada no coração do país"), ("Natividade", "cidade histórica colonial do ciclo do ouro e joias de filigrana")]},
]

# Lista COMPLETA de todos os 195 países soberanos reconhecidos (código, continente, bandeira, nome PT, nome EN, principais lugares turísticos)
# Tupla: (code, continent, flag, name_pt, name_en, [(place, topic_pt), ...])
WORLD_COUNTRIES_RAW: list[tuple[str, str, str, str, str, list[tuple[str, str]]]] = [
    # --- AMÉRICA DO SUL ---
    ("BR", "BR", "🇧🇷", "Brasil", "Brazil", [("Monte Alegre de Minas", "Capital Nacional do Abacaxi — 149 milhões de frutos/ano"), ("Ouro Preto", "barroco colonial e ciclo do ouro"), ("Holambra", "Capital Nacional das Flores"), ("Bonito", "rios cristalinos de calcário")]),
    ("AR", "SA", "🇦🇷", "Argentina", "Argentina", [("Ushuaia", "a cidade do Fim do Mundo na Terra do Fogo"), ("El Calafate", "Glaciar Perito Moreno que avança continuamente"), ("Bariloche", "lagos andinos e tradição do chocolate"), ("Salta", "Cerro de los Siete Colores e Tren a las Nubes")]),
    ("BO", "SA", "🇧🇴", "Bolívia", "Bolivia", [("Uyuni", "Salar de Uyuni, o maior espelho natural de sal do planeta"), ("Potosí", "Cerro Rico e história da prata colonial"), ("Copacabana", "Lago Titicaca e Isla del Sol")]),
    ("CL", "SA", "🇨🇱", "Chile", "Chile", [("San Pedro de Atacama", "oásis no deserto mais árido da Terra e céu astronômico"), ("Torres del Paine", "maciços graníticos da Patagônia chilena"), ("Ilha de Páscoa", "estátuas Moai gigantes no meio do Pacífico"), ("Valparaíso", "casas coloridas nos morros e elevadores centenários")]),
    ("CO", "SA", "🇨🇴", "Colômbia", "Colombia", [("Salento", "Vale do Cocora com as palmeiras de cera mais altas do mundo"), ("Cartagena das Índias", "cidade amuralhada caribenha histórica"), ("Guatapé", "Piedra del Peñol com 740 degraus e casas decoradas")]),
    ("EC", "SA", "🇪🇨", "Equador", "Ecuador", [("Ilhas Galápagos", "arquipélago que inspirou a teoria da evolução de Darwin"), ("Quito", "centro histórico colonial e Linha do Equador"), ("Baños de Agua Santa", "vulcão Tungurahua e cascatas andinas")]),
    ("GY", "SA", "🇬🇾", "Guiana", "Guyana", [("Cataratas Kaieteur", "uma das maiores quedas d'água de queda única do mundo"), ("Georgetown", "arquitetura de madeira colonial vitoriana")]),
    ("PY", "SA", "🇵🇾", "Paraguai", "Paraguay", [("Encarnación", "missões jesuíticas de Trinidad patrimônio da UNESCO"), ("Assunção", "uma das capitais mais antigas da América do Sul")]),
    ("PE", "SA", "🇵🇪", "Peru", "Peru", [("Cusco", "muros incas encaixados sem argamassa que resistem a terremotos"), ("Machu Picchu", "cidadela inca nas nuvens dos Andes"), ("Arequipa", "Cidade Branca construída com pedra vulcânica sillar"), ("Huacachina", "oásis natural cercado por dunas gigantes no deserto")]),
    ("SR", "SA", "🇸🇷", "Suriname", "Suriname", [("Paramaribo", "centro histórico de madeira patrimônio da UNESCO e diversidade cultural")]),
    ("UY", "SA", "🇺🇾", "Uruguai", "Uruguay", [("Colonia del Sacramento", "cidade fundada por portugueses no Rio da Prata em 1680"), ("Cabo Polonio", "vila isolada sem rede elétrica, dunas e leões-marinhos"), ("Punta del Este", "monumento La Mano na areia e encontro do Prata com o Atlântico")]),
    ("VE", "SA", "🇻🇪", "Venezuela", "Venezuela", [("Salto Ángel", "a cachoeira mais alta do mundo com 979 metros"), ("Parque Nacional Canaima", "tepuis milenares e lagoas rosadas"), ("Los Roques", "arquipélago de corais cristalinos no Caribe")]),

    # --- AMÉRICA DO NORTE & CENTRAL ---
    ("AG", "NA", "🇦🇬", "Antígua e Barbuda", "Antigua and Barbuda", [("English Harbour", "estaleiro naval histórico de Nelson e 365 praias")]),
    ("BS", "NA", "🇧🇸", "Bahamas", "Bahamas", [("Exuma", "águas azul-turquesa e ilha dos porcos nadadores"), ("Nassau", "história dos piratas do Caribe e arquitetura colonial")]),
    ("BB", "NA", "🇧🇧", "Barbados", "Barbados", [("Bridgetown", "centro histórico patrimônio da UNESCO e berço histórico do rum")]),
    ("BZ", "NA", "🇧🇿", "Belize", "Belize", [("Grande Buraco Azul", "sumidouro marinho gigante na segunda maior barreira de corais do mundo")]),
    ("CA", "NA", "🇨🇦", "Canadá", "Canada", [("Banff", "lagos glaciais azul-turquesa nas Montanhas Rochosas"), ("Cidade de Quebec", "única cidade murada da América do Norte fora do México"), ("Cataratas do Niágara", "volume monumental de água na fronteira")]),
    ("CR", "NA", "🇨🇷", "Costa Rica", "Costa Rica", [("La Fortuna", "Vulcão Arenal e fontes termais naturais"), ("Monteverde", "floresta nublada e pontes suspensas de biodiversidade")]),
    ("CU", "NA", "🇨🇺", "Cuba", "Cuba", [("Havana", "carros clássicos dos anos 50, Malecón e Havana Velha"), ("Trinidad", "cidade colonial açucareira perfeitamente preservada"), ("Vale de Viñales", "formações calcárias mogotes e plantações de tabaco")]),
    ("DM", "NA", "🇩🇲", "Dominica", "Dominica", [("Boiling Lake", "segundo maior lago de água fervente do mundo em ilha vulcânica")]),
    ("SV", "NA", "🇸🇻", "El Salvador", "El Salvador", [("Suchitoto", "cidade colonial do anil e vulcões da Ruta de las Flores")]),
    ("US", "NA", "🇺🇸", "Estados Unidos", "United States", [("Grand Canyon", "desfiladeiro esculpido pelo Rio Colorado há milhões de anos"), ("Savannah", "praças arborizadas com musgo espanhol e arquitetura histórica"), ("Sedona", "formações de arenito vermelho no deserto do Arizona"), ("Yellowstone", "primeiro parque nacional do mundo e gêiseres termais"), ("Nova Orleans", "berço do jazz e arquitetura do French Quarter")]),
    ("GD", "NA", "🇬🇩", "Granada", "Grenada", [("St. George's", "Ilha das Especiarias, noz-moscada e parque de esculturas subaquáticas")]),
    ("GT", "NA", "🇬🇹", "Guatemala", "Guatemala", [("Antigua Guatemala", "ruínas barrocas cercadas por três vulcões imponentes"), ("Tikal", "pirâmides maias gigantes emergindo da selva"), ("Lago Atitlán", "lago vulcânico cercado por vilarejos maias")]),
    ("HT", "NA", "🇭🇹", "Haiti", "Haiti", [("Citadelle Laferrière", "a maior fortaleza das Américas construída após a independência")]),
    ("HN", "NA", "🇭🇳", "Honduras", "Honduras", [("Copán", "sítio arqueológico maia famoso pelas esculturas em pedra"), ("Roatán", "barreira de corais mesoamericana")]),
    ("JM", "NA", "🇯🇲", "Jamaica", "Jamaica", [("Montanhas Azuis", "um dos cafés mais raros do mundo e origem do reggae"), ("Port Antonio", "Lagoa Azul e história cultural jamaicana")]),
    ("MX", "NA", "🇲🇽", "México", "México", [("Oaxaca", "capital gastronômica dos 7 moles, mezcal e Monte Albán"), ("Guanajuato", "cidade colorida com túneis subterrâneos e becos históricos"), ("Chichén Itzá", "pirâmide de Kukulcán e efeito solar nos equinócios"), ("San Miguel de Allende", "arquitetura barroca e arte colonial preservada")]),
    ("NI", "NA", "🇳🇮", "Nicarágua", "Nicaragua", [("Granada", "uma das cidades coloniais mais antigas das Américas e Ilha de Ometepe")]),
    ("PA", "NA", "🇵🇦", "Panamá", "Panamá", [("Canal do Panamá", "obra de engenharia que liga os oceanos Atlântico e Pacífico"), ("San Blas", "arquipélago de 365 ilhas governado pelo povo indígena Guna")]),
    ("DO", "NA", "🇩🇴", "República Dominicana", "Dominican Republic", [("Santo Domingo", "Zona Colonial, primeira cidade europeia permanente das Américas"), ("Samaná", "berçário natural de baleias jubarte")]),
    ("KN", "NA", "🇰🇳", "São Cristóvão e Neves", "Saint Kitts and Nevis", [("Fortaleza Brimstone Hill", "o Gibraltar das Índias Ocidentais patrimônio da UNESCO")]),
    ("LC", "NA", "🇱🇨", "Santa Lúcia", "Saint Lucia", [("Pitons", "picos vulcânicos gêmeos emergindo diretamente do Mar do Caribe")]),
    ("VC", "NA", "🇻🇨", "São Vicente e Granadinas", "Saint Vincent and the Grenadines", [("Bequia", "tradição naval artesanal e águas cristalinas das Granadinas")]),
    ("TT", "NA", "🇹🇹", "Trinidad e Tobago", "Trinidad and Tobago", [("Pitch Lake", "maior depósito natural de asfalto líquido do planeta")]),

    # --- EUROPA ---
    ("AL", "EU", "🇦🇱", "Albânia", "Albania", [("Berat", "a Cidade das Mil Janelas patrimônio da UNESCO"), ("Gjirokastër", "cidade de pedra otomana nas montanhas")]),
    ("DE", "EU", "🇩🇪", "Alemanha", "Germany", [("Rothenburg ob der Tauber", "vila medieval preservada na Rota Romântica"), ("Füssen", "Castelo de Neuschwanstein nos Alpes Bávaros"), ("Quedlinburg", "mais de 1.300 casas enxaimel medievais")]),
    ("AD", "EU", "🇦🇩", "Andorra", "Andorra", [("Andorra-a-Velha", "capital mais alta da Europa encravada nos Pirineus")]),
    ("AT", "EU", "🇦🇹", "Áustria", "Austria", [("Hallstatt", "mina de sal mais antiga do mundo e vila alpina à beira do lago"), ("Salzburgo", "cidade natal de Mozart e arquitetura barroca alpina"), ("Innsbruck", "casas coloridas cercadas pelos Alpes tiroleses")]),
    ("BE", "EU", "🇧🇪", "Bélgica", "Belgium", [("Bruges", "cidade medieval preservada, canais e tradição chocolateira"), ("Gante", "castelo medieval no centro urbano e torres históricas"), ("Dinant", "cidade encaixada sob penhasco e berço do inventor do saxofone")]),
    ("BY", "EU", "🇧🇾", "Bielorrússia", "Belarus", [("Castelo de Mir", "fortaleza renascentista patrimônio da UNESCO")]),
    ("BA", "EU", "🇧🇦", "Bósnia e Herzegovina", "Bosnia and Herzegovina", [("Mostar", "ponte otomana Stari Most do século XVI e saltadores tradicionais")]),
    ("BG", "EU", "🇧🇬", "Bulgária", "Bulgaria", [("Plovdiv", "uma das cidades continuamente habitadas mais antigas da Europa"), ("Mosteiro de Rila", "mosteiro colorido nas montanhas búlgaras")]),
    ("HR", "EU", "🇭🇷", "Croácia", "Croatia", [("Dubrovnik", "muralhas medievais sobre o Mar Adriático"), ("Lagos Plitvice", "16 lagos turquesa interligados por cachoeiras"), ("Rovinj", "vila veneziana na península da Ístria")]),
    ("DK", "EU", "🇩🇰", "Dinamarca", "Denmark", [("Copenhague", "casas coloridas de Nyhavn e cultura cicloviária"), ("Skagen", "ponto onde os mares do Norte e Báltico se encontram sem se misturar")]),
    ("SK", "EU", "🇸🇰", "Eslováquia", "Slovakia", [("Castelo de Spiš", "um dos maiores complexos de castelos medievais da Europa Central")]),
    ("SI", "EU", "🇸🇮", "Eslovênia", "Slovenia", [("Lago Bled", "ilha com igreja medieval no meio de um lago alpino"), ("Caverna de Postojna", "sistema cárstico gigante com trem subterrâneo")]),
    ("ES", "EU", "🇪🇸", "Espanha", "Spain", [("Ronda", "cidade construída sobre um desfiladeiro de 120 metros"), ("Granada", "Palácio da Alhambra e herança mourisca"), ("Setenil de las Bodegas", "casas brancas construídas sob rochas gigantes"), ("Sevilha", "Plaza de España e tradição do flamenco")]),
    ("EE", "EU", "🇪🇪", "Estônia", "Estonia", [("Tallinn", "cidade medieval hanseática perfeitamente preservada e sociedade digital")]),
    ("FI", "EU", "🇫🇮", "Finlândia", "Finland", [("Rovaniemi", "Círculo Polar Ártico, aurora boreal e vila oficial do Papai Noel"), ("Porvoo", "armazéns vermelhos históricos de madeira à beira do rio")]),
    ("FR", "EU", "🇫🇷", "França", "France", [("Colmar", "Pequena Veneza da Alsácia e casas enxaimel"), ("Monte Saint-Michel", "abadia medieval numa ilha cercada pelas maiores marés da Europa"), ("Annecy", "canais alpinos cristalinos na Alta Saboia"), ("Rocamadour", "vila sagrada incrustada num penhasco vertical")]),
    ("GR", "EU", "🇬🇷", "Grécia", "Greece", [("Meteora", "mosteiros construídos no topo de pilares rochosos de 400 metros"), ("Santorini", "casas brancas na caldeira de um vulcão milenar"), ("Atenas", "Acrópole, Partenon e berço da democracia")]),
    ("HU", "EU", "🇭🇺", "Hungria", "Hungary", [("Budapeste", "Parlamento às margens do Danúbio e banhos termais centenários"), ("Hollókő", "vila tradicional preservada patrimônio da UNESCO")]),
    ("IE", "EU", "🇮🇪", "Irlanda", "Ireland", [("Falésias de Moher", "paredões verticais de 214 metros sobre o Atlântico"), ("Galway", "música tradicional irlandesa e vilarejos coloridos")]),
    ("IS", "EU", "🇮🇸", "Islândia", "Iceland", [("Vík í Mýrdal", "praia de areia vulcânica negra Reynisfjara e colunas de basalto"), ("Geysir", "gêiseres geotérmicos que deram nome ao fenômeno no mundo"), ("Jökulsárlón", "lagoa glacial com icebergs azuis na Praia dos Diamantes")]),
    ("IT", "EU", "🇮🇹", "Itália", "Italy", [("Matera", "casas escavadas na rocha habitadas há mais de 9 mil anos"), ("Alberobello", "casas trulli com telhados cônicos de pedra sem argamassa"), ("Cinque Terre", "cinco vilas coloridas penduradas em penhascos da Ligúria"), ("Veneza", "cidade construída sobre 118 ilhas e mais de 400 pontes"), ("Civita di Bagnoregio", "a cidade que morre acessível por uma única ponte aérea")]),
    ("LV", "EU", "🇱🇻", "Letônia", "Latvia", [("Riga", "maior concentração de arquitetura Art Nouveau da Europa")]),
    ("LI", "EU", "🇱🇮", "Liechtenstein", "Liechtenstein", [("Vaduz", "principado alpino minúsculo e castelo sobre a montanha")]),
    ("LT", "EU", "🇱🇹", "Lituânia", "Lithuania", [("Trakai", "castelo gótico de tijolos vermelhos numa ilha no meio do lago")]),
    ("LU", "EU", "🇱🇺", "Luxemburgo", "Luxembourg", [("Cidade de Luxemburgo", "fortificações históricas e transporte público 100% gratuito no país")]),
    ("MK", "EU", "🇲🇰", "Macedônia do Norte", "North Macedonia", [("Ohrid", "um dos lagos mais antigos e profundos da Europa e 365 igrejas históricas")]),
    ("MT", "EU", "🇲🇹", "Malta", "Malta", [("Mdina", "a Cidade Silenciosa medieval cercada por muralhas douradas"), ("Valletta", "capital construída pelos Cavaleiros de São João")]),
    ("MD", "EU", "🇲🇩", "Moldávia", "Moldova", [("Mileștii Mici", "a maior adega subterrânea de vinhos do mundo com 200 km de túneis")]),
    ("MC", "EU", "🇲🇨", "Mônaco", "Monaco", [("Monte Carlo", "segundo menor país do mundo, circuito histórico e rochedo principesco")]),
    ("ME", "EU", "🇲🇪", "Montenegro", "Montenegro", [("Kotor", "baía cercada por montanhas íngremes e muralhas medievais"), ("Sveti Stefan", "antiga vila de pescadores numa ilhota ligada por faixa de areia")]),
    ("NO", "EU", "🇳🇴", "Noruega", "Norway", [("Reine", "vila de pescadores nas Ilhas Lofoten e sol da meia-noite"), ("Geirangerfjord", "fiorde patrimônio da UNESCO cercado por cachoeiras"), ("Tromsø", "capital do Ártico e observação da aurora boreal")]),
    ("NL", "EU", "🇳🇱", "Países Baixos (Holanda)", "Netherlands", [("Giethoorn", "vila sem ruas para carros onde tudo circula por canais de barco"), ("Kinderdijk", "19 moinhos de vento históricos que drenam terras abaixo do nível do mar"), ("Zaanse Schans", "moinhos tradicionais, queijos e tamancos de madeira")]),
    ("PL", "EU", "🇵🇱", "Polônia", "Poland", [("Wieliczka", "mina de sal centenária com catedrais inteiras esculpidas em sal"), ("Cracóvia", "praça medieval e lenda do Dragão de Wawel"), ("Zalipie", "vila onde quase todas as casas são pintadas à mão com flores")]),
    ("PT", "EU", "🇵🇹", "Portugal", "Portugal", [("Sintra", "palácios românticos coloridos, neblina e Quinta da Regaleira"), ("Monsanto", "aldeia construída entre e debaixo de pedras gigantes de granito"), ("Óbidos", "vila medieval murada famosa pela ginjinha e livrarias"), ("Nazaré", "cânion submarino que cria as maiores ondas surfáveis do planeta"), ("Porto", "Cais da Ribeira, azulejos e caves de vinho do Porto")]),
    ("GB", "EU", "🇬🇧", "Reino Unido", "United Kingdom", [("Edimburgo", "castelo sobre vulcão extinto e história escocesa"), ("Bibury", "vilarejo de casas de pedra do século XVII nas Cotswolds"), ("Calçada dos Gigantes", "40 mil colunas hexagonais de basalto na Irlanda do Norte"), ("Bath", "termas romanas reais preservadas há 2 mil anos")]),
    ("CZ", "EU", "🇨🇿", "República Tcheca", "Czech Republic", [("Český Krumlov", "vila medieval abraçada por uma curva perfeita do rio Moldava"), ("Praga", "Ponte Carlos e Relógio Astronômico funcionando desde 1410")]),
    ("RO", "EU", "🇷🇴", "Romênia", "Romania", [("Sighișoara", "cidadela medieval colorida da Transilvânia"), ("Castelo de Bran", "fortaleza nas montanhas dos Cárpatos ligada à lenda de Drácula")]),
    ("RU", "EU", "🇷🇺", "Rússia", "Russia", [("Lago Baikal", "o lago mais profundo do mundo que concentra 20% da água doce líquida da Terra"), ("São Petersburgo", "noites brancas, canais e Palácio de Inverno")]),
    ("SM", "EU", "🇸🇲", "San Marino", "San Marino", [("Monte Titano", "a república soberana mais antiga do mundo ainda existente, fundada em 301 d.C.")]),
    ("RS", "EU", "🇷🇸", "Sérvia", "Serbia", [("Drvengrad", "vila de madeira construída nas montanhas"), ("Belgrado", "fortaleza de Kalemegdan no encontro dos rios Danúbio e Sava")]),
    ("SE", "EU", "🇸🇪", "Suécia", "Sweden", [("Estocolmo", "capital construída sobre 14 ilhas e metrô que é galeria de arte"), ("Kiruna", "cidade ártica que está sendo movida inteira por causa da mina de ferro")]),
    ("CH", "EU", "🇨🇭", "Suíça", "Switzerland", [("Lauterbrunnen", "vale glacial cercado por 72 cachoeiras nos Alpes"), ("Zermatt", "vila sem carros a gasolina aos pés do Matterhorn"), ("Gruyères", "vila medieval que dá nome ao famoso queijo suíço")]),
    ("UA", "EU", "🇺🇦", "Ucrânia", "Ukraine", [("Lviv", "centro histórico multicultural e tradição centenária de cafés"), ("Túnel do Amor", "corredor ferroviário coberto por vegetação em Klevan")]),
    ("VA", "EU", "🇻🇦", "Vaticano", "Vatican City", [("Cidade do Vaticano", "o menor país do mundo em área e população, com a Capela Sistina")]),

    # --- ÁSIA & ORIENTE MÉDIO ---
    ("AF", "AS", "🇦🇫", "Afeganistão", "Afghanistan", [("Band-e Amir", "seis lagos azul-safira naturais formados por barragens minerais")]),
    ("SA", "AS", "🇸🇦", "Arábia Saudita", "Saudi Arabia", [("Al-Ula", "tumbas nabateias de Hegra esculpidas na rocha no deserto")]),
    ("AM", "AS", "🇦🇲", "Armênia", "Armenia", [("Mosteiro de Tatev", "acessado pelo teleférico reversível mais longo do mundo")]),
    ("AZ", "AS", "🇦🇿", "Azerbaijão", "Azerbaijan", [("Yanar Dag", "a Montanha de Fogo onde o gás natural arde sem parar há décadas"), ("Baku", "cidade antiga murada às margens do Mar Cáspio")]),
    ("BH", "AS", "🇧🇭", "Bahrein", "Bahrain", [("Árvore da Vida", "árvore solitária de 400 anos sobrevivendo no meio do deserto árido")]),
    ("BD", "AS", "🇧🇩", "Bangladesh", "Bangladesh", [("Sundarbans", "maior floresta de mangue do mundo e lar do tigre-de-bengala")]),
    ("BN", "AS", "🇧🇳", "Brunei", "Brunei", [("Kampong Ayer", "a maior vila sobre palafitas do mundo, chamada de Veneza do Oriente")]),
    ("BT", "AS", "🇧🇹", "Butão", "Bhutan", [("Mosteiro Ninho do Tigre", "construído num penhasco a 3.120 metros e país da Felicidade Interna Bruta")]),
    ("KH", "AS", "🇰🇭", "Camboja", "Cambodia", [("Angkor Wat", "o maior monumento religioso já construído pela humanidade")]),
    ("KZ", "AS", "🇰🇿", "Cazaquistão", "Kazakhstan", [("Lago Kaindy", "floresta submersa criada por um terremoto em 1911")]),
    ("CN", "AS", "🇨🇳", "China", "China", [("Zhangjiajie", "pilares de arenito flutuantes que inspiraram o filme Avatar"), ("Fenghuang", "cidade antiga sobre palafitas à beira do rio"), ("Muralha da China", "sistema de fortificações milenares que atravessa montanhas"), ("Chongqing", "metrópole montanhosa onde o trem atravessa um prédio residencial")]),
    ("CY", "EU", "🇨🇾", "Chipre", "Cyprus", [("Paphos", "mosaicos romanos milenares e rocha lendária de Afrodite")]),
    ("KP", "AS", "🇰🇵", "Coreia do Norte", "North Korea", [("Monte Paektu", "caldeira vulcânica com lago cristalino na fronteira coreana")]),
    ("KR", "AS", "🇰🇷", "Coreia do Sul", "South Korea", [("Busan", "Vila Cultural de Gamcheon com casas em degraus coloridos"), ("Gyeongju", "museu sem paredes da antiga dinastia Silla"), ("Ilha de Jeju", "tubos de lava vulcânica e mergulhadoras tradicionais Haenyeo")]),
    ("AE", "AS", "🇦🇪", "Emirados Árabes Unidos", "United Arab Emirates", [("Dubai", "Burj Khalifa com 828 metros e transformação de vila pesqueira em metrópole"), ("Abu Dhabi", "Grande Mesquita Sheikh Zayed e oásis de Al Ain")]),
    ("PH", "AS", "🇵🇭", "Filipinas", "Philippines", [("Banaue", "terraços de arroz esculpidos nas montanhas há 2 mil anos"), ("El Nido", "lagoas calcárias cristalinas em Palawan"), ("Bohol", "mais de 1.200 Colinas de Chocolate perfeitamente cônicas")]),
    ("GE", "AS", "🇬🇪", "Geórgia", "Georgia", [("Ushguli", "uma das aldeias permanentemente habitadas mais altas da Europa com torres medievais"), ("Tbilisi", "banhos sulfurosos e berço de 8 mil anos da produção de vinho")]),
    ("YE", "AS", "🇾🇪", "Iêmen", "Yemen", [("Ilha de Socotra", "árvores sangue-de-dragão que não existem em nenhum outro lugar da Terra"), ("Shibam", "a Manhattan do Deserto com prédios de barro de 500 anos")]),
    ("IN", "AS", "🇮🇳", "Índia", "India", [("Jaipur", "a Cidade Rosa pintada em 1876 em sinal de hospitalidade"), ("Agra", "Taj Mahal de mármore branco construído no século XVII"), ("Jodhpur", "a Cidade Azul do Rajastão sob o Forte Mehrangarh"), ("Varanasi", "uma das cidades continuamente habitadas mais antigas do planeta")]),
    ("ID", "AS", "🇮🇩", "Indonésia", "Indonesia", [("Ubud", "terraços de arroz de Tegallalang e templos em Bali"), ("Borobudur", "o maior templo budista do mundo construído no século IX"), ("Ilha de Komodo", "habitat natural do dragão-de-komodo e praia de areia rosa")]),
    ("IR", "AS", "🇮🇷", "Irã", "Iran", [("Isfahan", "Praça Naqsh-e Jahan e mesquitas de azulejos turquesa"), ("Yazd", "cidade histórica no deserto com torres de vento que funcionam como ar-condicionado natural")]),
    ("IQ", "AS", "🇮🇶", "Iraque", "Iraq", [("Babilônia", "berço da Mesopotâmia e dos lendários monumentos antigos"), ("Erbil", "cidadela habitada continuamente há mais de 6 mil anos")]),
    ("IL", "AS", "🇮🇱", "Israel", "Israel", [("Mar Morto", "ponto mais baixo em terra firme do planeta onde é impossível afundar"), ("Jerusalém", "cidade histórica milenar sagrada para três grandes religiões")]),
    ("JP", "AS", "🇯🇵", "Japão", "Japan", [("Shirakawa-go", "casas gassho-zukuri com telhados de palha projetados para aguentar neve pesada"), ("Kyoto", "antiga capital imperial com mais de 1.600 templos e floresta de bambu"), ("Nara", "cervos sagrados que circulam livres entre templos do século VIII"), ("Monte Fuji", "vulcão sagrado e símbolo cultural do Japão")]),
    ("JO", "AS", "🇯🇴", "Jordânia", "Jordan", [("Petra", "cidade rosa inteira esculpida em penhascos de arenito pelos nabateus"), ("Wadi Rum", "deserto vermelho com paisagem marciana")]),
    ("KW", "AS", "🇰🇼", "Kuwait", "Kuwait", [("Torres do Kuwait", "ícone arquitetônico e reservatórios de água sobre o Golfo")]),
    ("LA", "AS", "🇱🇦", "Laos", "Laos", [("Luang Prabang", "cachoeiras turquesa de Kuang Si e templos dourados no Mekong")]),
    ("LB", "AS", "🇱🇧", "Líbano", "Lebanon", [("Biblos", "uma das cidades mais antigas do mundo e berço do alfabeto fenício"), ("Baalbek", "templos romanos com alguns dos maiores blocos de pedra já movidos")]),
    ("MY", "AS", "🇲🇾", "Malásia", "Malaysia", [("George Town", "arte de rua, arquitetura multicultural e gastronomia em Penang"), ("Cavernas Batu", "templo hindu dentro de cavernas calcárias com escadaria arco-íris")]),
    ("MV", "AS", "🇲🇻", "Maldivas", "Maldives", [("Atol de Vaadhoo", "fenômeno natural do Mar de Estrelas causado por plâncton bioluminescente")]),
    ("MM", "AS", "🇲🇲", "Mianmar", "Myanmar", [("Bagan", "planície mágica com mais de 2.000 templos e pagodes antigos")]),
    ("MN", "AS", "🇲🇳", "Mongólia", "Mongolia", [("Deserto de Gobi", "dunas cantantes, fósseis de dinossauros e tradição nômade em tendas ger")]),
    ("NP", "AS", "🇳🇵", "Nepal", "Nepal", [("Katmandu", "templos hindus e budistas no Vale do Himalaia"), ("Pokhara", "espelho d'água refletindo os picos nevados da cordilheira Annapurna")]),
    ("OM", "AS", "🇴🇲", "Omã", "Oman", [("Wadi Shab", "oásis de piscinas esmeralda escondido dentro de cânions no deserto"), ("Nizwa", "forte circular histórico e mercado tradicional de prata")]),
    ("PS", "AS", "🇵🇸", "Palestina", "Palestine", [("Jericó", "uma das cidades mais antigas e de menor altitude já habitadas no mundo")]),
    ("PK", "AS", "🇵🇰", "Paquistão", "Pakistan", [("Vale de Hunza", "montanhas nevadas do Caracórum, damascos e famosa longevidade local")]),
    ("QA", "AS", "🇶🇦", "Catar", "Qatar", [("Doha", "Museu de Arte Islâmica e encontro das dunas do Mar Interior com o mar")]),
    ("KG", "AS", "🇰🇬", "Quirguistão", "Kyrgyzstan", [("Lago Issyk-Kul", "segundo maior lago alpino do mundo que nunca congela no inverno")]),
    ("SG", "AS", "🇸🇬", "Singapura", "Singapore", [("Gardens by the Bay", "superárvores tecnológicas e maior cachoeira interna do mundo")]),
    ("SY", "AS", "🇸🇾", "Síria", "Syria", [("Damasco", "uma das capitais continuamente habitadas mais antigas da história")]),
    ("LK", "AS", "🇱🇰", "Sri Lanka", "Sri Lanka", [("Sigiriya", "fortaleza e palácio antigo construídos no topo de uma rocha de 200 metros"), ("Ella", "Ponte dos Nove Arcos e trem panorâmico entre plantações de chá")]),
    ("TJ", "AS", "🇹🇯", "Tajiquistão", "Tajikistan", [("Rodovia do Pamir", "uma das estradas mais altas e cênicas do planeta")]),
    ("TW", "AS", "🇹🇼", "Taiwan", "Taiwan", [("Jiufen", "antiga vila de mineração de ouro nas montanhas iluminada por lanternas"), ("Desfiladeiro Taroko", "cânion esculpido em mármore natural")]),
    ("TH", "AS", "🇹🇭", "Tailândia", "Thailand", [("Chiang Mai", "templos dourados nas montanhas e festival das lanternas Yi Peng"), ("Chiang Rai", "Templo Branco Wat Rong Khun de arquitetura surreal"), ("Ayutthaya", "ruínas da antiga capital do Sião e raiz abraçando escultura de Buda")]),
    ("TL", "AS", "🇹🇱", "Timor-Leste", "Timor-Leste", [("Ilha de Ataúro", "um dos recifes de corais com maior biodiversidade marinha do planeta")]),
    ("TM", "AS", "🇹🇲", "Turcomenistão", "Turkmenistan", [("Cratera de Darvaza", "a cratera de gás natural que arde continuamente no deserto desde 1971")]),
    ("TR", "AS", "🇹🇷", "Turquia", "Turkey", [("Göreme", "Capadócia, chaminés de fada vulcânicas e cidades subterrâneas"), ("Pamukkale", "terraços brancos de travertino cheios de piscinas termais"), ("Istambul", "única grande metrópole dividida entre Europa e Ásia")]),
    ("UZ", "AS", "🇺🇿", "Uzbequistão", "Uzbekistan", [("Samarcanda", "joia da Rota da Seda com a Praça Registan de azulejos turquesa"), ("Khiva", "cidade-museu murada intacta no deserto")]),
    ("VN", "AS", "🇻🇳", "Vietnã", "Vietnam", [("Hoi An", "porto histórico iluminado por milhares de lanternas de seda"), ("Baía de Ha Long", "mais de 1.600 ilhotas calcárias emergindo de águas esmeralda"), ("Sapa", "terraços de arroz nas montanhas do norte")]),

    # --- ÁFRICA ---
    ("ZA", "AF", "🇿🇦", "África do Sul", "South Africa", [("Bo-Kaap", "bairro histórico de casas coloridas na Cidade do Cabo"), ("Montanha da Mesa", "uma das montanhas mais antigas da Terra, com topo plano sobre o oceano")]),
    ("AO", "AF", "🇦🇴", "Angola", "Angola", [("Quedas de Kalandula", "uma das maiores cachoeiras em volume de água da África"), ("Fenda da Tundavala", "abismo panorâmico de mais de mil metros na Serra da Leba")]),
    ("DZ", "AF", "🇩🇿", "Argélia", "Algeria", [("Constantina", "a Cidade das Pontes suspensa sobre um desfiladeiro profundo"), ("Tassili n'Ajjer", "floresta de pedra no Saara com arte rupestre milenar")]),
    ("BJ", "AF", "🇧🇯", "Benim", "Benin", [("Ganvié", "a Veneza da África construída sobre palafitas no Lago Nokoué")]),
    ("BW", "AF", "🇧🇼", "Botsuana", "Botswana", [("Delta do Okavango", "maior delta interior do mundo que deságua no meio do deserto")]),
    ("BF", "AF", "🇧🇫", "Burkina Faso", "Burkina Faso", [("Tiébélé", "casas reais Kassena pintadas à mão com padrões geométricos tradicionais")]),
    ("BI", "AF", "🇧🇮", "Burundi", "Burundi", [("Lago Tanganica", "segundo lago mais profundo e longo de água doce do mundo")]),
    ("CV", "AF", "🇨🇻", "Cabo Verde", "Cape Verde", [("Ilha de Santo Antão", "vales verdes vertiginosos e trilhas de pedra no meio do Atlântico"), ("Ilha do Fogo", "vila construída dentro da caldeira de um vulcão ativo e vinho vulcânico")]),
    ("CM", "AF", "🇨🇲", "Camarões", "Cameroon", [("Monte Camarões", "vulcão ativo mais alto da África Ocidental")]),
    ("TD", "AF", "🇹🇩", "Chade", "Chad", [("Lagos de Ounianga", "oásis de lagos coloridos no coração do deserto do Saara")]),
    ("KM", "AF", "🇰🇲", "Comores", "Comoros", [("Grande Comore", "Ilhas do Perfume famosas pela produção de ylang-ylang e baunilha")]),
    ("CG", "AF", "🇨🇬", "Congo", "Republic of the Congo", [("Parque Nacional Odzala", "florestas tropicais intocadas e clareiras naturais")]),
    ("CI", "AF", "🇨🇮", "Costa do Marfim", "Ivory Coast", [("Yamoussoukro", "Basílica de Nossa Senhora da Paz, uma das maiores igrejas do mundo")]),
    ("DJ", "AF", "🇩🇯", "Djibuti", "Djibouti", [("Lago Assal", "ponto mais baixo da África e um dos lagos mais salgados da Terra")]),
    ("EG", "AF", "🇪🇬", "Egito", "Egypt", [("Gizé", "Grande Pirâmide, a única das 7 Maravilhas do Mundo Antigo ainda de pé"), ("Oásis de Siwa", "lagoas de sal cristalino e fortaleza de barro no deserto"), ("Luxor", "o maior museu a céu aberto do Egito Antigo")]),
    ("ER", "AF", "🇪🇷", "Eritreia", "Eritrea", [("Asmara", "cidade modernista Art Déco nas montanhas patrimônio da UNESCO")]),
    ("SZ", "AF", "🇸🇿", "Essuatíni", "Eswatini", [("Vale de Ezulwini", "Vale do Céu com reservas naturais e artesanato tradicional")]),
    ("ET", "AF", "🇪🇹", "Etiópia", "Ethiopia", [("Lalibela", "11 igrejas medievais inteiras escavadas de cima para baixo na rocha"), ("Depressão de Danakil", "paisagem geotérmica colorida de enxofre e sal")]),
    ("GA", "AF", "🇬🇦", "Gabão", "Gabon", [("Parque Nacional Loango", "praias selvagens onde hipopótamos chegam a entrar no mar")]),
    ("GM", "AF", "🇬🇲", "Gâmbia", "Gambia", [("Círculos de Pedra da Senegâmbia", "monumentos megalíticos milenares patrimônio da UNESCO")]),
    ("GH", "AF", "🇬🇭", "Gana", "Ghana", [("Cape Coast", "fortalezas históricas costeiras e floresta de Kakum com passarelas nas copas")]),
    ("GN", "AF", "🇬🇳", "Guiné", "Guinea", [("Fouta Djallon", "planalto de cachoeiras onde nascem grandes rios da África Ocidental")]),
    ("GW", "AF", "🇬🇼", "Guiné-Bissau", "Guinea-Bissau", [("Arquipélago dos Bijagós", "reserva da biosfera de ilhas selvagens e cultura matriarcal")]),
    ("GQ", "AF", "🇬🇶", "Guiné Equatorial", "Equatorial Guinea", [("Ilha de Bioko", "florestas vulcânicas e praias de desova de tartarugas marinhas")]),
    ("LS", "AF", "🇱🇸", "Lesoto", "Lesotho", [("Reino no Céu", "único país do mundo com todo o território acima de 1.400 metros de altitude")]),
    ("LR", "AF", "🇱🇷", "Libéria", "Liberia", [("Robertsport", "ondas perfeitas e florestas costeiras históricas")]),
    ("LY", "AF", "🇱🇾", "Líbia", "Libya", [("Ghadames", "a Pérola do Deserto, cidade-oásis branca adaptada ao calor extremo")]),
    ("MG", "AF", "🇲🇬", "Madagascar", "Madagascar", [("Avenida dos Baobás", "árvores gigantes centenárias únicas de Madagascar"), ("Tsingy de Bemaraha", "floresta de agulhas de calcário afiadas")]),
    ("MW", "AF", "🇲🇼", "Malaui", "Malawi", [("Lago Malaui", "o Lago das Estrelas com mais espécies de peixes do que qualquer outro lago")]),
    ("ML", "AF", "🇲🇱", "Mali", "Mali", [("Djenné", "Grande Mesquita, o maior edifício de barro cru do planeta"), ("Timbuktu", "lendário centro histórico de manuscritos e bibliotecas antigas")]),
    ("MA", "AF", "🇲🇦", "Marrocos", "Morocco", [("Chefchaouen", "a Pérola Azul nas Montanhas do Rif com ruas e paredes pintadas de azul"), ("Aït Benhaddou", "cidade fortificada de barro na antiga rota das caravanas"), ("Fez", "maior medina sem carros do mundo e universidade mais antiga em funcionamento")]),
    ("MU", "AF", "🇲🇺", "Maurício", "Mauritius", [("Chamarel", "Terra das Sete Cores e ilusão óptica da Cachoeira Submarina")]),
    ("MR", "AF", "🇲🇷", "Mauritânia", "Mauritania", [("Estrutura de Richat", "o Olho do Saara, formação geológica circular visível do espaço")]),
    ("MZ", "AF", "🇲🇿", "Moçambique", "Mozambique", [("Ilha de Moçambique", "primeira capital histórica e arquitetura luso-suaíli patrimônio da UNESCO"), ("Arquipélago de Bazaruto", "dunas douradas encontrando águas azul-turquesa")]),
    ("NA", "AF", "🇳🇦", "Namíbia", "Namibia", [("Deadvlei", "árvores petrificadas há 900 anos cercadas pelas dunas vermelhas mais altas do mundo"), ("Kolmanskop", "cidade fantasma de diamantes invadida pela areia do deserto")]),
    ("NE", "AF", "🇳🇪", "Níger", "Niger", [("Agadez", "centro histórico no Saara com minarete de barro de 27 metros")]),
    ("NG", "AF", "🇳🇬", "Nigéria", "Nigeria", [("Rocha Zuma", "monólito natural gigante de 725 metros perto de Abuja")]),
    ("KE", "AF", "🇰🇪", "Quênia", "Kenya", [("Maasai Mara", "Grande Migração anual da vida selvagem"), ("Ilha de Lamu", "cidade suaíli histórica onde o transporte tradicional é feito por barcos e jumentos")]),
    ("CF", "AF", "🇨🇫", "República Centro-Africana", "Central African Republic", [("Dzanga-Sangha", "floresta primária onde elefantes-da-floresta se reúnem em clareiras minerais")]),
    ("CD", "AF", "🇨🇩", "República Democrática do Congo", "Democratic Republic of the Congo", [("Parque Nacional de Virunga", "parque mais antigo da África e vulcão Nyiragongo")]),
    ("RW", "AF", "🇷🇼", "Ruanda", "Rwanda", [("Kigali", "a Terra das Mil Colinas conhecida pela limpeza urbana e conservação ambiental")]),
    ("ST", "AF", "🇸🇹", "São Tomé e Príncipe", "Sao Tome and Principe", [("Pico Cão Grande", "agulha vulcânica dramática de 663 metros emergindo da selva e história do cacau")]),
    ("SN", "AF", "🇸🇳", "Senegal", "Senegal", [("Lago Retba", "o Lago Rosa de altíssima salinidade perto de Dakar"), ("Ilha de Gorée", "casas coloridas históricas patrimônio da UNESCO")]),
    ("SL", "AF", "🇸🇱", "Serra Leoa", "Sierra Leone", [("Ilhas Banana", "praias tropicais de águas cristalinas e história costeira")]),
    ("SC", "AF", "🇸🇨", "Seicheles", "Seychelles", [("La Digue", "praia Anse Source d'Argent com blocos gigantes de granito esculpidos pelo mar")]),
    ("SO", "AF", "🇸🇴", "Somália", "Somalia", [("Laas Geel", "cavernas com algumas das pinturas rupestres mais preservadas do Chifre da África")]),
    ("SD", "AF", "🇸🇩", "Sudão", "Sudan", [("Meroé", "mais de 200 pirâmides núbias antigas no meio do deserto")]),
    ("SS", "AF", "🇸🇸", "Sudão do Sul", "South Sudan", [("Sudd", "uma das maiores áreas úmidas tropicais de papiro do planeta")]),
    ("TZ", "AF", "🇹🇿", "Tanzânia", "Tanzania", [("Zanzibar", "Ilha das Especiarias, Stone Town e história do cravo-da-índia"), ("Monte Kilimanjaro", "montanha isolada mais alta do mundo, com neve perto da Linha do Equador")]),
    ("TG", "AF", "🇹🇬", "Togo", "Togo", [("Koutammakou", "casas-torre tradicionais de barro Takienta patrimônio da UNESCO")]),
    ("TN", "AF", "🇹🇳", "Tunísia", "Tunisia", [("Sidi Bou Said", "vila branca e azul debruçada sobre o Mediterrâneo"), ("Matmata", "casas subterrâneas trogloditas que serviram de cenário para Star Wars")]),
    ("UG", "AF", "🇺🇬", "Uganda", "Uganda", [("Floresta de Bwindi", "floresta impenetrável milenar e nascentes do Rio Nilo em Jinja")]),
    ("ZM", "AF", "🇿🇲", "Zâmbia", "Zambia", [("Cataratas Vitória", "Mosi-oa-Tunya, 'A Fumaça que Troveja', com 1,7 km de largura")]),
    ("ZW", "AF", "🇿🇼", "Zimbábue", "Zimbabwe", [("Grande Zimbábue", "cidade medieval de pedra construída sem argamassa que deu nome ao país")]),

    # --- OCEANIA ---
    ("AU", "OC", "🇦🇺", "Austrália", "Australia", [("Coober Pedy", "cidade subterrânea no deserto onde casas e igrejas ficam debaixo da terra"), ("Uluru", "monólito sagrado vermelho no coração do Outback"), ("Lago Hillier", "lago naturalmente cor-de-rosa chiclete ao lado do oceano"), ("Grande Barreira de Corais", "maior estrutura viva visível do espaço")]),
    ("FJ", "OC", "🇫🇯", "Fiji", "Fiji", [("Ilhas Yasawa", "lagoas cristalinas e tradições ancestrais fijianas")]),
    ("MH", "OC", "🇲🇭", "Ilhas Marshall", "Marshall Islands", [("Atol de Majuro", "país formado inteiramente por atóis estreitos de coral no Pacífico")]),
    ("SB", "OC", "🇸🇧", "Ilhas Salomão", "Solomon Islands", [("Lagoa Marovo", "maior lagoa de água salgada do mundo cercada por recifes")]),
    ("KI", "OC", "🇰🇮", "Kiribati", "Kiribati", [("Ilha Kiritimati", "primeiro país do mundo a celebrar a chegada de cada Ano Novo")]),
    ("FM", "OC", "🇫🇲", "Micronésia", "Micronesia", [("Nan Madol", "cidade antiga de canais construída com troncos de basalto sobre um recife")]),
    ("NR", "OC", "🇳🇷", "Nauru", "Nauru", [("Ilha de Nauru", "menor república insular independente do mundo")]),
    ("NZ", "OC", "🇳🇿", "Nova Zelândia", "New Zealand", [("Queenstown", "origem histórica do bungee jump comercial e corrida do ouro"), ("Cavernas Waitomo", "teto iluminado naturalmente por milhares de larvas bioluminescentes"), ("Milford Sound", "fiorde dramático com cachoeiras caindo de paredões de 1.200 metros")]),
    ("PW", "OC", "🇵🇼", "Palau", "Palau", [("Rock Islands", "centenas de ilhotas em forma de cogumelo e Lago das Águas-Vivas")]),
    ("PG", "OC", "🇵🇬", "Papua-Nova Guiné", "Papua New Guinea", [("Terras Altas", "país com mais de 800 idiomas falados, recorde mundial de diversidade linguística")]),
    ("WS", "OC", "🇼🇸", "Samoa", "Samoa", [("To Sua Ocean Trench", "piscina natural gigante de 30 metros conectada ao oceano por túnel de lava")]),
    ("TO", "OC", "🇹🇴", "Tonga", "Tonga", [("Ha'amonga 'a Maui", "monumento megalítico de coral do século XIII conhecido como Stonehenge do Pacífico")]),
    ("TV", "OC", "🇹🇻", "Tuvalu", "Tuvalu", [("Funafuti", "atol estreito onde a pista do aeroporto vira praça comunitária quando não há voos")]),
    ("VU", "OC", "🇻🇺", "Vanuatu", "Vanuatu", [("Ilha de Tanna", "Vulcão Yasur acessível e vila tradicional da ilha")]),
]


def get_world_atlas() -> dict[str, Any]:
    countries = [
        {
            "code": c[0],
            "continent": c[1],
            "flag": c[2],
            "name_pt": c[3],
            "name_en": c[4],
            "places": [{"place": p[0], "topic": p[1]} for p in c[5]],
        }
        for c in WORLD_COUNTRIES_RAW
    ]
    countries.sort(key=lambda x: (0 if x["code"] == "BR" else 1, x["name_pt"]))
    return {
        "continents": CONTINENTS,
        "countries": countries,
        "total_countries": len(countries),
        "brazil_states": [
            {
                "uf": st["uf"],
                "name": st["name"],
                "region": st["region"],
                "places": [{"place": p[0], "topic": p[1], "region": f"{st['name']} • {st['uf']}"} for p in st["places"]],
            }
            for st in BRAZIL_STATES
        ],
    }


def find_country(code_or_name: str) -> dict[str, Any] | None:
    needle = (code_or_name or "").strip().lower()
    if not needle:
        return None
    for c in WORLD_COUNTRIES_RAW:
        if c[0].lower() == needle or c[3].lower() == needle or c[4].lower() == needle:
            return {
                "code": c[0],
                "continent": c[1],
                "flag": c[2],
                "name_pt": c[3],
                "name_en": c[4],
                "places": [{"place": p[0], "topic": p[1]} for p in c[5]],
            }
    return None


WIKIMEDIA_UA = "ClipForgeAI/2.0 (https://github.com/clipforge-ai; contact@clipforge.local) python-httpx/0.28"


def discover_tourist_places_for_country(
    country_name: str,
    country_code: str = "",
    brazil_uf: str = "",
    exclude_places: list[str] | None = None,
    limit: int = 10,
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
) -> list[dict[str, str]]:
    """Descobre NOVOS pontos turísticos, cidades históricas e curiosidades reais de QUALQUER país ou estado brasileiro.
    Combina IA (Gemini/Ollama/Groq/OpenAI) + curadoria + Wikipédia OpenSearch, evitando sempre repetir lugares já exibidos."""
    from backend.core.config import load_settings
    from backend.core.llm_providers import generate_json

    excl = {p.strip().lower() for p in (exclude_places or []) if p and str(p).strip()}
    out: list[dict[str, str]] = []
    seen: set[str] = set(excl)

    cc = (country_code or "").strip().upper()
    uf = (brazil_uf or "").strip().upper()
    st_obj = next((s for s in BRAZIL_STATES if s["uf"].upper() == uf), None) if (cc == "BR" and uf) else None
    c_obj = find_country(cc or country_name) if cc != "BR" else None

    target_label = (
        f"o estado de {st_obj['name']} ({st_obj['uf']}), no Brasil"
        if st_obj
        else ("todo o Brasil (cidades e estados variados)" if cc == "BR" else f"o país {c_obj['name_pt'] if c_obj else country_name}")
    )
    default_region = (
        f"{st_obj['name']} • {st_obj['uf']}"
        if st_obj
        else (c_obj["name_pt"] if c_obj else country_name)
    )

    # 1. Descoberta inteligente via IA (gera 10 lugares REAIS e diferentes a cada clique, para qualquer um dos 195 países!)
    excl_list_txt = ", ".join(sorted(list(excl))[:30]) if excl else "nenhum"
    system_prompt = (
        "Você é um curador especialista em geografia, turismo e curiosidades culturais verdadeiras do mundo todo.\n"
        "Liste lugares REAIS, verificáveis (cidades históricas, vilas curiosas, monumentos, maravilhas naturais ou destinos turísticos marcantes).\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- PROIBIDO inventar cidades ou fatos falsos.\n"
        "- NUNCA repita nenhum lugar listado em 'Já exibidos'.\n"
        "- Para cada lugar, informe 'place' (nome exato do lugar/cidade), 'region' (estado/província ou país curto, ex.: 'Minas Gerais • MG' ou 'Japão') "
        "e 'topic' (curiosidade real curta em Português-BR, 6 a 14 palavras).\n"
        'Responda EXCLUSIVAMENTE em JSON válido: {"places": [{"place": "...", "region": "...", "topic": "..."}]}'
    )
    user_prompt = (
        f"Descubra {limit} lugares turísticos e cidades com curiosidades REAIS em: {target_label}.\n"
        f"Já exibidos (NÃO REPETIR): {excl_list_txt}"
    )

    call_llm = llm_fn or generate_json
    try:
        res = call_llm(user_prompt, system_prompt, ai_cfg or load_settings().get("ai", {}))
        items = (res.get("places") if isinstance(res, dict) else None) or []
        for it in items:
            if not isinstance(it, dict):
                continue
            pl = str(it.get("place") or "").strip()
            if not pl or pl.lower() in seen:
                continue
            seen.add(pl.lower())
            reg = str(it.get("region") or default_region).strip()
            top = str(it.get("topic") or f"destino turístico e curiosidade real em {default_region}").strip()
            out.append(
                {
                    "place": pl,
                    "region": reg,
                    "topic": top,
                    "country_code": cc or (c_obj["code"] if c_obj else ""),
                    "country_name": "Brasil" if cc == "BR" else (c_obj["name_pt"] if c_obj else country_name),
                }
            )
            if len(out) >= limit:
                break
    except Exception:
        pass

    # 2. Complementa com lugares curados ainda não exibidos (caso a IA não esteja configurada ou falte completar)
    if len(out) < limit:
        curated_pool: list[dict[str, str]] = []
        if st_obj:
            curated_pool = [
                {"place": p[0], "region": f"{st_obj['name']} • {st_obj['uf']}", "topic": p[1], "country_code": "BR", "country_name": "Brasil"}
                for p in st_obj["places"]
            ]
        elif cc == "BR":
            curated_pool = [
                {"place": p[0], "region": f"{s['name']} • {s['uf']}", "topic": p[1], "country_code": "BR", "country_name": "Brasil"}
                for s in BRAZIL_STATES
                for p in s["places"]
            ]
            random.shuffle(curated_pool)
        elif c_obj:
            curated_pool = [
                {"place": p["place"], "region": c_obj["name_pt"], "topic": p["topic"], "country_code": c_obj["code"], "country_name": c_obj["name_pt"]}
                for p in c_obj["places"]
            ]
        for item in curated_pool:
            if item["place"].lower() not in seen:
                seen.add(item["place"].lower())
                out.append(item)
                if len(out) >= limit:
                    break

    # 3. Complemento via Wikipédia OpenSearch (com User-Agent oficial compatível, sem CirrusSearch busy!)
    if len(out) < limit:
        search_term = f"{st_obj['name']}" if st_obj else (c_obj["name_pt"] if c_obj else country_name)
        try:
            r = httpx.get(
                "https://pt.wikipedia.org/w/api.php",
                params={"action": "opensearch", "search": search_term, "limit": 12, "format": "json"},
                headers={"User-Agent": WIKIMEDIA_UA},
                timeout=10.0,
            )
            if r.status_code == 200:
                arr = r.json()
                titles = arr[1] if isinstance(arr, list) and len(arr) > 1 else []
                for t in titles:
                    t_clean = str(t or "").strip()
                    if not t_clean or t_clean.lower() in seen or t_clean.lower() == search_term.lower():
                        continue
                    seen.add(t_clean.lower())
                    out.append(
                        {
                            "place": t_clean,
                            "region": default_region,
                            "topic": f"história e curiosidade real em {default_region}",
                            "country_code": cc or (c_obj["code"] if c_obj else ""),
                            "country_name": "Brasil" if cc == "BR" else (c_obj["name_pt"] if c_obj else country_name),
                        }
                    )
                    if len(out) >= limit:
                        break
        except Exception:
            pass

    return out[:limit]


def pick_random_world_place(
    continent_id: str = "ALL",
    country_code: str = "",
    brazil_uf: str = "",
    exclude_places: list[str] | None = None,
    ai_cfg: dict[str, Any] | None = None,
    llm_fn=None,
) -> dict[str, str]:
    excl = {p.strip().lower() for p in (exclude_places or []) if p and str(p).strip()}
    cont = (continent_id or "ALL").strip().upper()
    cc = (country_code or "").strip().upper()
    uf = (brazil_uf or "").strip().upper()

    # 1. Brasil selecionado explicitamente (via country_code='BR' OU continent_id='BR')
    if cc == "BR" or (cont == "BR" and not cc):
        if uf:
            st = next((s for s in BRAZIL_STATES if s["uf"].upper() == uf), None)
            if st:
                cands = [
                    {"place": p[0], "region": f"{st['name']} • {st['uf']}", "topic": p[1], "country_code": "BR", "country_name": "Brasil"}
                    for p in st["places"]
                ]
                fresh = [c for c in cands if c["place"].lower() not in excl]
                if fresh:
                    return random.choice(fresh)
                # Esgotou os curados desse estado -> descobre um NOVO real via IA/Wikipédia!
                extra = discover_tourist_places_for_country(
                    f"{st['name']}, Brasil", country_code="BR", brazil_uf=uf, exclude_places=list(excl), limit=5, ai_cfg=ai_cfg, llm_fn=llm_fn
                )
                return random.choice(extra) if extra else random.choice(cands)
        all_br = [
            {"place": p[0], "region": f"{st['name']} • {st['uf']}", "topic": p[1], "country_code": "BR", "country_name": "Brasil"}
            for st in BRAZIL_STATES
            for p in st["places"]
        ]
        fresh = [c for c in all_br if c["place"].lower() not in excl]
        return random.choice(fresh or all_br)

    # 2. País específico selecionado (ex.: Japão, Itália, Egito...)
    if cc:
        c = find_country(cc)
        if c:
            cands = [
                {"place": p["place"], "region": c["name_pt"], "topic": p["topic"], "country_code": c["code"], "country_name": c["name_pt"]}
                for p in c["places"]
            ]
            fresh = [x for x in cands if x["place"].lower() not in excl]
            if fresh:
                return random.choice(fresh)
            # Se todos os curados desse país já foram sorteados, descobre NOVOS lugares reais nesse país!
            extra = discover_tourist_places_for_country(
                c["name_pt"], country_code=c["code"], exclude_places=list(excl), limit=5, ai_cfg=ai_cfg, llm_fn=llm_fn
            )
            if extra:
                return random.choice(extra)
            if cands:
                return random.choice(cands)

    # 3. Continente específico ou Mundo Todo (country_code == "") -> sorteia primeiro o PAÍS igualmente (evita enviesar só no Brasil!)
    eligible_countries = [
        c for c in WORLD_COUNTRIES_RAW
        if (cont == "ALL" or c[1] == cont)
    ]
    random.shuffle(eligible_countries)
    for c in eligible_countries:
        if c[0] == "BR":
            cands = [
                {"place": p[0], "region": f"{st['name']} • {st['uf']}", "topic": p[1], "country_code": "BR", "country_name": "Brasil"}
                for st in BRAZIL_STATES
                for p in st["places"]
            ]
        else:
            cands = [
                {"place": p[0], "region": c[3], "topic": p[1], "country_code": c[0], "country_name": c[3]}
                for p in c[5]
            ]
        fresh = [x for x in cands if x["place"].lower() not in excl]
        if fresh:
            return random.choice(fresh)

    # Fallback se literalmente tudo já tiver sido sorteado
    picked_c = random.choice(eligible_countries or WORLD_COUNTRIES_RAW)
    p0 = picked_c[5][0]
    return {"place": p0[0], "region": picked_c[3], "topic": p0[1], "country_code": picked_c[0], "country_name": picked_c[3]}

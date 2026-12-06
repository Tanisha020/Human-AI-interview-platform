import {AIAnswerAnalysis,AIProvider,AIQuestion,InterviewContext} from "./ai-provider";
import {OllamaProvider} from "./ollama-provider";
import {gradeWithCustomModel} from "./model-service-client";
import {getBankQuestionByText} from "./question-bank";
let provider:AIProvider|null=null;
function getProvider():AIProvider{
 if(provider)return provider;
 const selected=(process.env.AI_PROVIDER||"ollama").toLowerCase();
 if(selected==="ollama"||selected==="custom"||selected==="hybrid"){provider=new OllamaProvider();return provider;}
 throw new Error(`Unsupported AI provider: ${selected}`);
}
export async function generateAIQuestion(context:InterviewContext):Promise<AIQuestion>{return getProvider().generateQuestion(context);}
export async function analyzeCandidateAnswer(context:InterviewContext,answer:string):Promise<AIAnswerAnalysis>{
 const selected=(process.env.AI_PROVIDER||"ollama").toLowerCase();
 if(selected==="custom"||selected==="hybrid"){
  const bankQuestion=getBankQuestionByText(context.currentQuestion||"");
  try {
   return await gradeWithCustomModel({
    question:context.currentQuestion||"Interview question",
    referenceAnswer:bankQuestion?.reference_answer,
    keyPoints:bankQuestion?.key_points,
    answer
   });
  } catch(error) {
   if((process.env.CUSTOM_MODEL_FALLBACK||"ollama").toLowerCase()==="off")throw error;
   console.warn("Custom grader unavailable; falling back to Ollama:",error);
  }
 }
 return getProvider().analyzeAnswer(context,answer);
}

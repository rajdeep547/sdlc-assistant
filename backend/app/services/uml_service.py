"""
UML Diagram Generation Service using Groq AI.
Generates PlantUML diagrams from requirements.
"""

import json
import re
import logging
from typing import List, Dict, Any
import groq
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

PLANTUML_SERVER = "https://www.plantuml.com/plantuml"

class UMLService:
    """Service for generating UML diagrams from requirements."""

    def __init__(self):
        self.client = groq.Groq(api_key=settings.GROQ_API_KEY)
        self.model = settings.GROQ_MODEL
        self.temperature = 0.3  # Lower temperature for structured output
        self.max_tokens = 4000

    @staticmethod
    async def render_diagram(plantuml_code: str, fmt: str = "svg") -> bytes:
        """Render PlantUML source to an image via the public PlantUML server."""
        if fmt not in ("svg", "png"):
            fmt = "svg"
        # PlantUML's "~h" prefix means: what follows is plain hex, no deflate needed.
        encoded = plantuml_code.encode("utf-8").hex()
        url = f"{PLANTUML_SERVER}/{fmt}/~h{encoded}"

        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=20.0)
            response.raise_for_status()
            return response.content
    
    async def generate_class_diagram(self, requirements: List[Dict]) -> str:
        """Generate PlantUML class diagram from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Software Architect. Generate a PlantUML class diagram based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid PlantUML code. No markdown, no explanations.
        
        The diagram should include:
        1. Main entities/classes from the requirements
        2. Their attributes (at least 3-4 per class)
        3. Their methods/functions
        4. Relationships between classes (association, inheritance, composition)
        
        Format:
        @startuml
        class ClassName {{
            - attribute1: Type
            - attribute2: Type
            + method1(): ReturnType
        }}
        
        Class1 --> Class2 : relationship
        @enduml
        
        Generate a comprehensive class diagram with 5-8 classes.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Software Architect. Return only valid PlantUML code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return self._clean_plantuml(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating class diagram: {e}")
            raise
    
    async def generate_sequence_diagram(self, requirements: List[Dict]) -> str:
        """Generate PlantUML sequence diagram from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Software Architect. Generate a PlantUML sequence diagram based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid PlantUML code. No markdown, no explanations.
        
        The diagram should show:
        1. Main actors (users, systems)
        2. Key interactions between components
        3. Timeline of operations
        
        Format:
        @startuml
        actor User
        participant "System" as System
        participant "Database" as DB
        
        User -> System: action()
        System -> DB: query()
        DB --> System: result()
        System --> User: response()
        @enduml
        
        Generate a sequence diagram showing 3-5 key flows.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Software Architect. Return only valid PlantUML code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return self._clean_plantuml(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating sequence diagram: {e}")
            raise
    
    async def generate_use_case_diagram(self, requirements: List[Dict]) -> str:
        """Generate PlantUML use case diagram from requirements."""
        req_text = json.dumps(requirements, indent=2)
        
        prompt = f"""
        You are a Senior Software Architect. Generate a PlantUML use case diagram based on these requirements:
        
        Requirements:
        {req_text}
        
        IMPORTANT: Return ONLY valid PlantUML code. No markdown, no explanations.
        
        The diagram should include:
        1. Main actors (users, systems)
        2. Key use cases (what users can do)
        3. Relationships between actors and use cases
        
        Format:
        @startuml
        left to right direction
        actor "Actor1" as A1
        actor "Actor2" as A2
        
        rectangle System {{
            usecase "Use Case 1" as UC1
            usecase "Use Case 2" as UC2
        }}
        
        A1 --> UC1
        A2 --> UC2
        @enduml
        
        Generate a use case diagram with 5-8 use cases.
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a Senior Software Architect. Return only valid PlantUML code."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return self._clean_plantuml(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error generating use case diagram: {e}")
            raise
    
    def _clean_plantuml(self, response: str) -> str:
        """Clean PlantUML code from AI response."""
        # Remove markdown code blocks if present
        response = re.sub(r'```plantuml\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        
        # Ensure it starts with @startuml and ends with @enduml
        if not response.strip().startswith('@startuml'):
            response = '@startuml\n' + response
        if not response.strip().endswith('@enduml'):
            response = response + '\n@enduml'
        
        return response.strip()
import json, random, os
from typing import Dict, List, Set
import tiktoken, threading, json
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans
import numpy as np
from typing import List, Dict, Any
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum


embedder = SentenceTransformer("all-MiniLM-L6-v2")  
llm_model = "gemma3:12b"

file_update_lock = threading.Lock()


TONE_INSTRUCTIONS = {
    "luxury": "Write with sophisticated elegance, refined vocabulary, and opulent imagery. Use upscale, graceful language that appeals to high-end buyers.",
    "family_friendly": "Write in a warm, inviting tone suitable for families. Emphasize comfort, practicality, safety, and community without sounding salesy.",
    "investor": "Write with a pragmatic, ROI-focused tone. Emphasize features that relate to value, location, low-maintenance, future returns, and market potential.",
    "minimalist_modern": "Use clean, simple, and contemporary language. Prioritize design, function, and minimalistic appeal with a modern architectural focus.",
    "professional": "Use a polished, neutral, and informative tone. Present facts clearly and concisely, appealing to serious buyers or agents reviewing listings.",
    "creative": "Use imaginative and expressive language. Let the description paint a vivid picture while staying grounded in the input data.",
    "seo_optimized": "Craft the description to be SEO-friendly. Use keyword-rich phrasing without sacrificing readability, targeting online real estate search behavior."
}

starting_used = ["Welcome to the", "Nestled in the heart of", "Discover the beauty of"]

def count_tokens(text: str, model: str = "gpt-3.5-turbo") -> int:
    try:
        enc = tiktoken.encoding_for_model(model)
    except Exception:
        enc = tiktoken.get_encoding("cl100k_base")  
    return len(enc.encode(text))


class RetrievalStrategy(Enum):
    SEMANTIC_DIVERSITY = "semantic_diversity"
    STRATIFIED_SAMPLING = "stratified_sampling"
    CONSTRAINT_GUIDED = "constraint_guided"
    MULTI_FACETED = "multi_faceted"
    

@dataclass
class PropertyFeatures:
    """Structured representation of key property characteristics"""
    property_type: str
    price_range: str  
    architectural_style: str
    key_amenities: Set[str]
    room_count_category: str  
    outdoor_features: Set[str]
    luxury_indicators: Set[str]
    
    @classmethod
    def from_input_data(cls, input_data) -> 'PropertyFeatures':
        """Extract structured features from raw input data - adapted for your MLS format"""
        try:
            
            if isinstance(input_data, str):
                
                input_str = input_data
            elif isinstance(input_data, dict) and 'input' in input_data:
                
                input_str = input_data['input']
            else:
                
                data = input_data
                input_str = None
            
            
            if input_str:
                parsed_data = {}
                for item in input_str.split(', '):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        
                        if value.startswith('[') and value.endswith(']'):
                            
                            value = value[1:-1]  
                            if value:  
                                parsed_data[key] = [item.strip().strip("'\"") for item in value.split(',')]
                            else:
                                parsed_data[key] = []
                        else:
                            
                            try:
                                if '.' in value:
                                    parsed_data[key] = float(value)
                                else:
                                    parsed_data[key] = int(value)
                            except ValueError:
                                parsed_data[key] = value
                data = parsed_data
            
            
            def safe_get_numeric(data, key, default=0):
                """Safely extract numeric value from data"""
                value = data.get(key, default)
                if isinstance(value, str):
                    try:
                        return float(value) if '.' in value else int(value)
                    except (ValueError, TypeError):
                        return default
                return value if isinstance(value, (int, float)) and not np.isnan(value) else default
            
            def safe_get_string(data, key, default='unknown'):
                """Safely extract string value from data"""
                value = data.get(key, default)
                return str(value) if value is not None else default
            
            
            price = safe_get_numeric(data, 'ListPrice', safe_get_numeric(data, 'CurrentPrice', 0))
            
            if price > 2000000:
                price_range = "luxury"
            elif price > 800000:
                price_range = "mid-range"
            else:
                price_range = "budget"
            
            
            bedrooms = safe_get_numeric(data, 'BedroomsTotal', safe_get_numeric(data, 'BedrmsAboveGrade', 0))
            bathrooms = safe_get_numeric(data, 'BathroomsTotal', safe_get_numeric(data, 'BathroomsFull', 0))
            
            total_rooms = bedrooms + bathrooms
            if total_rooms >= 6:
                room_count_category = "large"
            elif total_rooms >= 4:
                room_count_category = "medium"
            else:
                room_count_category = "small"
            
            
            amenities = set()
            outdoor_features = set()
            luxury_indicators = set()
            
            
            appliances = data.get('Appliances', [])
            if isinstance(appliances, list):
                for appliance in appliances:
                    if isinstance(appliance, str):
                        amenities.add(appliance.lower())
            
            
            construction_materials = safe_get_string(data, 'ConstructionMaterials', '')
            if construction_materials:
                materials = construction_materials.lower()
                if any(luxury in materials for luxury in ['brick', 'stone', 'concrete', 'stucco']):
                    luxury_indicators.add('premium_construction')
            
            
            flooring = safe_get_string(data, 'Flooring', '')
            if flooring:
                flooring_lower = flooring.lower()
                if any(luxury in flooring_lower for luxury in ['marble', 'granite', 'hardwood', 'tile']):
                    luxury_indicators.add('premium_flooring')
            
            
            patio_features = safe_get_string(data, 'PatioAndPorchFeatures', '')
            if patio_features and patio_features != 'unknown':
                outdoor_features.add(patio_features.lower())
                
            lot_features = safe_get_string(data, 'LotFeatures', '')
            if lot_features and lot_features != 'unknown':
                outdoor_features.add(lot_features.lower())
                
            
            lot_acres = safe_get_numeric(data, 'LotSizeAcres', 0)
            if lot_acres > 1.0:
                luxury_indicators.add('large_lot')
                
            
            fireplaces = safe_get_numeric(data, 'FireplacesTotal', 0)
            if fireplaces > 1:
                luxury_indicators.add('multiple_fireplaces')
                
            
            garage_spaces = safe_get_numeric(data, 'GarageSpaces', 0)
            if garage_spaces >= 3:
                luxury_indicators.add('large_garage')
            
            return cls(
                property_type=safe_get_string(data, 'PropertySubType', safe_get_string(data, 'StructureType', 'unknown')),
                price_range=price_range,
                architectural_style=safe_get_string(data, 'ArchitecturalStyle', 'unknown'),
                key_amenities=amenities,
                room_count_category=room_count_category,
                outdoor_features=outdoor_features,
                luxury_indicators=luxury_indicators
            )
        except Exception as e:
            print(f"[WARNING] Error parsing property features: {e}")
            
            return cls(
                property_type='unknown',
                price_range='budget',
                architectural_style='unknown',
                key_amenities=set(),
                room_count_category='small',
                outdoor_features=set(),
                luxury_indicators=set()
            )

class AdvancedRAGRetriever:
    def __init__(self, jsonl_path: str, embeddings_path: str, rebuild_index: bool = False):
        """
        Advanced RAG retriever with multiple retrieval strategies
        
        Args:
            jsonl_path: Path to JSONL file with examples
            embeddings_path: Path to precomputed embeddings
            rebuild_index: Whether to rebuild the search index
        """
        
        self.examples = []
        with open(jsonl_path, 'r', encoding='utf-8') as f:
            for line in f:
                self.examples.append(json.loads(line))
        
        self.embeddings = np.load(embeddings_path)
        if len(self.embeddings) != len(self.examples):
            raise ValueError(f"Mismatch: {len(self.embeddings)} embeddings vs {len(self.examples)} examples")
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")
        
        
        self.output_embeddings_cache_path = embeddings_path


        
        if rebuild_index or not os.path.exists(self.output_embeddings_cache_path):
            output_texts = [ex.get('output', '') for ex in self.examples]
            print("[INFO] Computing output embeddings for style clustering...")
            self.output_embeddings = self.embedder.encode(output_texts, show_progress_bar=True)
            np.save(self.output_embeddings_cache_path, self.output_embeddings)
        else:
            print("[INFO] Loading cached output embeddings for style clustering...")
            self.output_embeddings = np.load(self.output_embeddings_cache_path)

        
        self._build_feature_index()
        self._build_style_clusters()
        self._build_diversity_tracker()
        
        print(f"[INFO] Loaded {len(self.examples)} examples with advanced indexing")

    def _build_feature_index(self):
        """Create indexes based on property features"""
        self.feature_index = defaultdict(list)
        self.style_index = defaultdict(list)
        self.price_index = defaultdict(list)
        
        for i, example in enumerate(self.examples):
            
            input_data = example.get('input', '')  
            features = PropertyFeatures.from_input_data(input_data)
            
            
            self.feature_index[features.property_type].append(i)
            self.style_index[features.architectural_style].append(i)
            self.price_index[features.price_range].append(i)
            
            
            for amenity in features.key_amenities:
                self.feature_index[f"amenity_{amenity}"].append(i)

    def _build_style_clusters(self):
        try:
            if len(self.examples) < 10:
                self.style_clusters = {0: list(range(len(self.examples)))}
                return
            
            
            
            
            n_clusters = min(8, len(self.examples) // 3)
            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            cluster_labels = kmeans.fit_predict(self.output_embeddings)
            
            self.style_clusters = defaultdict(list)
            for i, cluster_id in enumerate(cluster_labels):
                self.style_clusters[cluster_id].append(i)
            
            print(f"[INFO] Created {n_clusters} style clusters")
        except Exception as e:
            print(f"[WARNING] Error building style clusters: {e}")
            self.style_clusters = {0: list(range(len(self.examples)))}

    def _build_diversity_tracker(self):
        """Track recently used examples to avoid repetition"""
        self.recent_usage = defaultdict(int)
        self.usage_decay = 0.9  

    def _embed_input(self, input_data) -> np.ndarray:
        """Create a more sophisticated input embedding - adapted for your MLS format"""
        try:
            
            if isinstance(input_data, dict):
                
                flat_input = ", ".join(f"{k}: {v}" for k, v in input_data.items() if v not in [None, "", []])
            else:
                
                flat_input = str(input_data)
            
            
            features = PropertyFeatures.from_input_data(input_data)
            feature_text = f"type: {features.property_type} style: {features.architectural_style} "
            feature_text += f"price_range: {features.price_range} rooms: {features.room_count_category}"
            
            
            if features.luxury_indicators:
                feature_text += f" luxury_features: {' '.join(features.luxury_indicators)}"
            if features.outdoor_features:
                feature_text += f" outdoor: {' '.join(features.outdoor_features)}"
            
            combined_input = f"{flat_input} {feature_text}"
            
            
            embedding = self.embedder.encode(combined_input)
            
            
            if np.any(np.isnan(embedding)) or np.any(np.isinf(embedding)):
                print(f"[WARNING] Invalid embedding generated, using fallback")
                
                embedding = self.embedder.encode(flat_input)
            
            return embedding
            
        except Exception as e:
            print(f"[ERROR] Error creating embedding: {e}")
            
            return self.embedder.encode("default property")

    def _calculate_diversity_penalty(self, example_indices: List[int]) -> np.ndarray:
        """Calculate penalty based on recent usage"""
        try:
            penalties = np.array([self.recent_usage.get(i, 0) for i in example_indices])
            return penalties * 0.3  # Penalty weight
        except Exception as e:
            print(f"[WARNING] Error calculating diversity penalty: {e}")
            return np.zeros(len(example_indices))

    def _semantic_diversity_retrieve(self, input_query: Dict, top_k: int) -> List[Dict]:
        """Retrieve examples using semantic similarity with diversity enforcement"""
        try:
            query_embedding = self._embed_input(input_query)
            similarities = cosine_similarity([query_embedding], self.embeddings)[0]
            similarities = np.nan_to_num(similarities, nan=0.0, posinf=1.0, neginf=0.0)
            
            # Apply diversity penalty
            diversity_penalties = self._calculate_diversity_penalty(range(len(similarities)))
            adjusted_scores = similarities - diversity_penalties[:len(similarities)]
            
            # Select top candidates with diversity
            selected_indices = []
            remaining_indices = list(range(len(similarities)))
            
            for _ in range(min(top_k, len(remaining_indices))):
                # Get best remaining candidate
                best_idx = max(remaining_indices, key=lambda i: adjusted_scores[i])
                selected_indices.append(best_idx)
                remaining_indices.remove(best_idx)
                
                # Reduce scores of similar examples
                if remaining_indices:
                    best_embedding = self.embeddings[best_idx:best_idx+1]
                    remaining_embeddings = self.embeddings[remaining_indices]
                    similarities_to_best = cosine_similarity(best_embedding, remaining_embeddings)[0]
                    
                    for i, rem_idx in enumerate(remaining_indices):
                        adjusted_scores[rem_idx] -= similarities_to_best[i] * 0.2  # Diversity weight
            
            return [self.examples[i] for i in selected_indices]
        except Exception as e:
            print(f"[ERROR] Error in semantic diversity retrieval: {e}")
            return self.examples[:top_k]

    def _stratified_sampling_retrieve(self, input_query: Dict, top_k: int) -> List[Dict]:
        """Retrieve examples using stratified sampling across different categories"""
        try:
            features = PropertyFeatures.from_input_data(input_query)
            
            # Get candidates from different strata
            candidates = set()
            
            # Same property type (high priority)
            candidates.update(self.feature_index.get(features.property_type, [])[:top_k*2])
            
            # Same price range
            candidates.update(self.price_index.get(features.price_range, [])[:top_k])
            
            # Same architectural style
            candidates.update(self.style_index.get(features.architectural_style, [])[:top_k])
            
            # Different style clusters for diversity
            for cluster_id, indices in self.style_clusters.items():
                candidates.update(random.sample(indices, min(2, len(indices))))
            
            if not candidates:
                candidates = set(range(len(self.examples)))
            
            # Rank candidates by similarity
            query_embedding = self._embed_input(input_query)
            candidate_list = list(candidates)
            candidate_embeddings = self.embeddings[candidate_list]
            similarities = cosine_similarity([query_embedding], candidate_embeddings)[0]
            similarities = np.nan_to_num(similarities, nan=0.0, posinf=1.0, neginf=0.0)
            
            # Apply diversity penalty
            diversity_penalties = self._calculate_diversity_penalty(candidate_list)
            adjusted_scores = similarities - diversity_penalties[:len(similarities)]
            
            # Select top examples
            top_indices = np.argsort(adjusted_scores)[-top_k:][::-1]
            selected_indices = [candidate_list[i] for i in top_indices]
            
            return [self.examples[i] for i in selected_indices]
        except Exception as e:
            print(f"[ERROR] Error in stratified sampling retrieval: {e}")
            return self.examples[:top_k]

    def _constraint_guided_retrieve(self, input_query: Dict, top_k: int) -> List[Dict]:
        """Retrieve examples that match specific constraints and feature patterns"""
        try:
            features = PropertyFeatures.from_input_data(input_query)
            
            # Define constraint matching
            constraint_scores = np.zeros(len(self.examples))
            
            for i, example in enumerate(self.examples):
                try:
                    example_features = PropertyFeatures.from_input_data(example.get('input', ''))
                    score = 0
                    
                    # Exact matches get high scores
                    if example_features.property_type == features.property_type:
                        score += 2.0
                    if example_features.price_range == features.price_range:
                        score += 1.5
                    if example_features.architectural_style == features.architectural_style:
                        score += 1.0
                    
                    # Feature overlap scoring
                    amenity_overlap = len(features.key_amenities & example_features.key_amenities)
                    score += amenity_overlap * 0.5
                    
                    luxury_overlap = len(features.luxury_indicators & example_features.luxury_indicators)
                    score += luxury_overlap * 0.3
                    
                    constraint_scores[i] = score
                except Exception as e:
                    print(f"[WARNING] Error scoring example {i}: {e}")
                    constraint_scores[i] = 0.0
            
            # Validate constraint scores
            constraint_scores = np.nan_to_num(constraint_scores, nan=0.0, posinf=1.0, neginf=0.0)
            
            # Combine with semantic similarity
            query_embedding = self._embed_input(input_query)
            
            # Ensure embeddings are valid
            if query_embedding is None or len(query_embedding) == 0:
                print("[ERROR] Invalid query embedding")
                return self.examples[:top_k]  # Fallback
            
            # Calculate semantic scores with error handling
            try:
                semantic_scores = cosine_similarity([query_embedding], self.embeddings)[0]
                # Validate semantic scores
                semantic_scores = np.nan_to_num(semantic_scores, nan=0.0, posinf=1.0, neginf=0.0)
            except Exception as e:
                print(f"[ERROR] Error calculating semantic similarity: {e}")
                semantic_scores = np.ones(len(self.examples)) * 0.5  # Fallback uniform scores
            
            # Ensure arrays have same length
            if len(constraint_scores) != len(semantic_scores):
                print(f"[ERROR] Score length mismatch: {len(constraint_scores)} vs {len(semantic_scores)}")
                min_len = min(len(constraint_scores), len(semantic_scores))
                constraint_scores = constraint_scores[:min_len]
                semantic_scores = semantic_scores[:min_len]
            
            # Normalize scores to prevent overflow
            if np.max(constraint_scores) > 0:
                constraint_scores = constraint_scores / np.max(constraint_scores)
            if np.max(semantic_scores) > 0:
                semantic_scores = semantic_scores / np.max(semantic_scores)
            
            # Weighted combination
            combined_scores = 0.6 * constraint_scores + 0.4 * semantic_scores
            
            # Apply diversity penalty
            diversity_penalties = self._calculate_diversity_penalty(range(len(combined_scores)))
            
            # Ensure penalty array matches score array length
            if len(diversity_penalties) != len(combined_scores):
                diversity_penalties = diversity_penalties[:len(combined_scores)]
            
            final_scores = combined_scores - diversity_penalties
            
            # Final validation
            final_scores = np.nan_to_num(final_scores, nan=0.0, posinf=1.0, neginf=0.0)
            
            # Get top indices safely
            top_indices = np.argsort(final_scores)[-top_k:][::-1]
            
            return [self.examples[i] for i in top_indices if i < len(self.examples)]
            
        except Exception as e:
            print(f"[ERROR] Error in constraint guided retrieval: {e}")
            # Fallback to simple retrieval
            return self.examples[:top_k]

    def _multi_faceted_retrieve(self, input_query: Dict, top_k: int) -> List[Dict]:
        """Combine multiple retrieval strategies for robust selection"""
        try:
            # Get candidates from different strategies
            semantic_examples = self._semantic_diversity_retrieve(input_query, top_k)
            stratified_examples = self._stratified_sampling_retrieve(input_query, top_k)
            constraint_examples = self._constraint_guided_retrieve(input_query, top_k)
            
            # Combine and deduplicate
            all_candidates = []
            seen_indices = set()
            
            # Prioritize constraint-guided results
            for example in constraint_examples:
                try:
                    idx = self.examples.index(example)
                    if idx not in seen_indices:
                        all_candidates.append(example)
                        seen_indices.add(idx)
                except ValueError:
                    continue
            
            # Add semantic and stratified results
            for example_list in [semantic_examples, stratified_examples]:
                for example in example_list:
                    try:
                        idx = self.examples.index(example)
                        if idx not in seen_indices and len(all_candidates) < top_k:
                            all_candidates.append(example)
                            seen_indices.add(idx)
                    except ValueError:
                        continue
            
            return all_candidates[:top_k]
        except Exception as e:
            print(f"[ERROR] Error in multi-faceted retrieval: {e}")
            return self.examples[:top_k]

    def retrieve(self, input_query: Dict, top_k: int = 3, 
                strategy: RetrievalStrategy = RetrievalStrategy.MULTI_FACETED) -> List[Dict]:
        """
        Main retrieval method with multiple strategies
        
        Args:
            input_query: Property input data
            top_k: Number of examples to retrieve
            strategy: Retrieval strategy to use
        
        Returns:
            List of retrieved examples
        """
        try:
            # Update usage tracking (decay previous usage)
            for idx in self.recent_usage:
                self.recent_usage[idx] *= self.usage_decay
            
            # Ensure top_k is reasonable
            top_k = min(top_k, len(self.examples))
            
            # Retrieve based on strategy
            if strategy == RetrievalStrategy.SEMANTIC_DIVERSITY:
                results = self._semantic_diversity_retrieve(input_query, top_k)
            elif strategy == RetrievalStrategy.STRATIFIED_SAMPLING:
                results = self._stratified_sampling_retrieve(input_query, top_k)
            elif strategy == RetrievalStrategy.CONSTRAINT_GUIDED:
                results = self._constraint_guided_retrieve(input_query, top_k)
            else:  # MULTI_FACETED
                results = self._multi_faceted_retrieve(input_query, top_k)
            
            # Update usage tracking for selected examples
            for example in results:
                try:
                    idx = self.examples.index(example)
                    self.recent_usage[idx] += 1.0
                except ValueError:
                    continue
            
            return results
            
        except Exception as e:
            print(f"[ERROR] Error in retrieve method: {e}")
            # Return fallback results
            return self.examples[:top_k]

    def get_retrieval_stats(self) -> Dict:
        """Get statistics about the retrieval system with maximum safety"""
        try:
            return {
                "total_examples": len(self.examples),
                "feature_categories": len(self.feature_index),
                "style_clusters": len(self.style_clusters),
                "recent_usage_entries": len(self.recent_usage),
                "embeddings_shape": self.embeddings.shape if hasattr(self.embeddings, 'shape') else 'unknown',
                "embedder_available": self.embedder is not None
            }
        except Exception as e:
            return {
                "error": str(e),
                "total_examples": len(self.examples) if hasattr(self, 'examples') else 0,
                "status": "degraded"
            } 

retriever = AdvancedRAGRetriever(r"data/property_data_clean.jsonl", r"data/embeddings.npy")  # Path to your JSONL


def update_property_data_and_embeddings(new_data, retriever, json_path=r"data/property_data_clean.jsonl", emb_path="data/embeddings.npy"):
    with file_update_lock:  # Acquire lock
        try:
            
            with open(json_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(new_data) + "\n")

            
            new_embedding = retriever.embedder.encode(new_data["input"])
            new_embedding = np.array(new_embedding).reshape(1, -1)

            
            existing_embeddings = np.load(emb_path)
            updated_embeddings = np.vstack([existing_embeddings, new_embedding])
            np.save(emb_path, updated_embeddings)

            
            retriever.examples.append(new_data)
            retriever.embeddings = updated_embeddings
        except Exception as e:
            print(f"[ERROR] Failed to update property data: {e}")
from flask import Flask, request, jsonify
from flask_cors import CORS
from config import config
from utils.document_processor import DocumentProcessor
from utils.hybrid_retriever import HybridRetriever
from utils.rag_generator import RAGGenerator

app = Flask(__name__)
CORS(app)

document_processor = DocumentProcessor()
hybrid_retriever = HybridRetriever()
rag_generator = RAGGenerator()

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'python-rag-service'
    })

@app.route('/api/v1/document/process', methods=['POST'])
def process_document():
    try:
        if request.content_type and 'multipart/form-data' in request.content_type:
            file_path = request.form.get('file_path')
            document_id = request.form.get('document_id')
            file_type = request.form.get('file_type')
        else:
            data = request.get_json()
            file_path = data.get('file_path')
            document_id = data.get('document_id')
            file_type = data.get('file_type')

        if not file_path:
            return jsonify({
                'success': False,
                'error': 'Missing file_path parameter'
            }), 400

        doc_id = int(document_id) if document_id else None
        
        result = document_processor.process_document(
            file_path=file_path,
            file_type=file_type,
            document_id=doc_id
        )

        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/document/batch-process', methods=['POST'])
def batch_process_documents():
    try:
        data = request.get_json()
        documents = data.get('documents', [])

        if not documents:
            return jsonify({
                'success': False,
                'error': 'No documents provided'
            }), 400

        results = document_processor.process_documents_batch(documents)
        
        return jsonify({
            'success': True,
            'total': len(results),
            'results': results
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/document/<int:document_id>', methods=['DELETE'])
def delete_document(document_id):
    try:
        result = document_processor.delete_document(document_id)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'document_id': document_id,
            'error': str(e)
        }), 500

@app.route('/api/v1/retrieve', methods=['POST'])
def retrieve():
    try:
        data = request.get_json()
        
        query = data.get('query')
        document_ids = data.get('document_ids')
        top_k = data.get('top_k', config.MAX_RETRIEVAL_RESULTS)

        if not query:
            return jsonify({
                'success': False,
                'error': 'Missing query parameter'
            }), 400

        results = hybrid_retriever.retrieve(
            query=query,
            document_ids=document_ids,
            top_k=top_k
        )

        return jsonify({
            'success': True,
            'query': query,
            'total_results': len(results),
            'results': results
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/generate', methods=['POST'])
def generate():
    try:
        data = request.get_json()
        
        query = data.get('query')
        contexts = data.get('contexts', [])
        conversation_history = data.get('conversation_history', [])

        if not query:
            return jsonify({
                'success': False,
                'error': 'Missing query parameter'
            }), 400

        if contexts:
            result = rag_generator.generate(
                query=query,
                contexts=contexts,
                conversation_history=conversation_history
            )
        else:
            result = rag_generator.generate_without_context(
                query=query,
                conversation_history=conversation_history
            )

        result['success'] = True
        return jsonify(result)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/rag/query', methods=['POST'])
def rag_query():
    try:
        data = request.get_json()
        
        query = data.get('query')
        document_ids = data.get('document_ids')
        top_k = data.get('top_k', config.MAX_RETRIEVAL_RESULTS)
        conversation_history = data.get('conversation_history', [])

        if not query:
            return jsonify({
                'success': False,
                'error': 'Missing query parameter'
            }), 400

        retrieval_results = hybrid_retriever.retrieve(
            query=query,
            document_ids=document_ids,
            top_k=top_k
        )

        contexts = []
        for result in retrieval_results:
            contexts.append({
                'content': result.get('content', ''),
                'document_title': f"Document {result.get('document_id', 'Unknown')}",
                'chunk_index': result.get('chunk_index', 0),
                'score': result.get('final_score', 0.0)
            })

        if contexts:
            generation_result = rag_generator.generate(
                query=query,
                contexts=contexts,
                conversation_history=conversation_history
            )
        else:
            generation_result = rag_generator.generate_without_context(
                query=query,
                conversation_history=conversation_history
            )

        return jsonify({
            'success': True,
            'query': query,
            'retrieval_results': retrieval_results,
            'generation_result': generation_result
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/v1/index/save', methods=['POST'])
def save_index():
    try:
        hybrid_retriever.save_index()
        return jsonify({
            'success': True,
            'message': 'Index saved successfully'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=config.FLASK_DEBUG
    )
